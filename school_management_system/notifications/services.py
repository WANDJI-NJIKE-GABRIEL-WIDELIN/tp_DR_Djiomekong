"""
Notification service layer for sending emails and SMS.
Integrates with Django's email backend and Twilio for SMS.
"""
import logging
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from .models import NotificationLog, UserNotificationPreference

logger = logging.getLogger('school_management')


class EmailService:
    """Service for sending emails"""
    
    @staticmethod
    def send_email(to_email, subject, message, recipient_user=None):
        """
        Send email and log the attempt.
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            message: Email body (plain text or HTML)
            recipient_user: User object (optional)
        
        Returns:
            NotificationLog instance
        """
        log = NotificationLog.objects.create(
            recipient=recipient_user,
            recipient_email=to_email,
            type='email',
            subject=subject,
            message=message,
            provider='SMTP',
            status='pending'
        )
        
        try:
            # Send email
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[to_email],
                fail_silently=False,
            )
            
            # Update log
            log.status = 'sent'
            log.sent_at = timezone.now()
            log.save()
            
            logger.info(f"Email sent to {to_email}: {subject}")
            return log
            
        except Exception as e:
            # Log failure
            log.status = 'failed'
            log.error_message = str(e)
            log.save()
            
            logger.error(f"Email failed to {to_email}: {str(e)}")
            raise


class SMSService:
    """Service for sending SMS via Twilio"""
    
    def __init__(self):
        """Initialize Twilio client if credentials are configured"""
        self.enabled = all([
            hasattr(settings, 'TWILIO_ACCOUNT_SID'),
            hasattr(settings, 'TWILIO_AUTH_TOKEN'),
            hasattr(settings, 'TWILIO_FROM_NUMBER')
        ])
        
        if self.enabled:
            try:
                from twilio.rest import Client
                self.client = Client(
                    settings.TWILIO_ACCOUNT_SID,
                    settings.TWILIO_AUTH_TOKEN
                )
            except ImportError:
                logger.warning("Twilio package not installed. Install with: pip install twilio")
                self.enabled = False
        else:
            logger.warning("Twilio credentials not configured in settings")
    
    def send_sms(self, to_phone, message, recipient_user=None):
        """
        Send SMS and log the attempt.
        
        Args:
            to_phone: Recipient phone number (E.164 format)
            message: SMS message (max 1600 chars)
            recipient_user: User object (optional)
        
        Returns:
            NotificationLog instance
        """
        log = NotificationLog.objects.create(
            recipient=recipient_user,
            recipient_phone=to_phone,
            type='sms',
            message=message,
            provider='Twilio',
            status='pending'
        )
        
        if not self.enabled:
            log.status = 'failed'
            log.error_message = 'SMS service not configured'
            log.save()
            logger.error("SMS not sent: Service not configured")
            return log
        
        try:
            # Send SMS via Twilio
            twilio_message = self.client.messages.create(
                to=to_phone,
                from_=settings.TWILIO_FROM_NUMBER,
                body=message
            )
            
            # Update log
            log.status = 'sent'
            log.sent_at = timezone.now()
            log.external_id = twilio_message.sid
            log.save()
            
            logger.info(f"SMS sent to {to_phone}")
            return log
            
        except Exception as e:
            # Log failure
            log.status = 'failed'
            log.error_message = str(e)
            log.save()
            
            logger.error(f"SMS failed to {to_phone}: {str(e)}")
            raise


class NotificationService:
    """
    High-level notification service.
    Handles template rendering, user preferences, and multi-channel sending.
    """
    
    def __init__(self):
        self.email_service = EmailService()
        self.sms_service = SMSService()
    
    def send_notification(self, user, template, context_dict):
        """
        Send notification using template and respect user preferences.
        
        Args:
            user: User object
            template: NotificationTemplate object
            context_dict: Dictionary of variables for template rendering
        
        Returns:
            dict with status of email and/or SMS
        """
        results = {'email': None, 'sms': None}
        
        # Get or create user preferences
        preferences, _ = UserNotificationPreference.objects.get_or_create(
            user=user
        )
        
        # Render template
        rendered = template.render(context_dict)
        
        # Get contact info
        email = user.email or preferences.alternate_email
        
        # Try to get phone from user profile
        phone = None
        if hasattr(user, 'profile'):
            phone = user.profile.phone_number
        if not phone:
            phone = preferences.alternate_phone
        
        # Send email if applicable
        if template.type in ['email', 'both']:
            if preferences.can_send_notification('email', template.category):
                if email:
                    try:
                        results['email'] = self.email_service.send_email(
                            to_email=email,
                            subject=rendered.get('subject', ''),
                            message=rendered.get('email_body', ''),
                            recipient_user=user
                        )
                    except Exception as e:
                        logger.error(f"Failed to send email to {user.username}: {e}")
        
        # Send SMS if applicable
        if template.type in ['sms', 'both']:
            if preferences.can_send_notification('sms', template.category):
                if phone:
                    try:
                        results['sms'] = self.sms_service.send_sms(
                            to_phone=phone,
                            message=rendered.get('sms_body', ''),
                            recipient_user=user
                        )
                    except Exception as e:
                        logger.error(f"Failed to send SMS to {user.username}: {e}")
        
        return results
    
    def send_bulk_notification(self, users, template, context_dict_func):
        """
        Send notification to multiple users.
        
        Args:
            users: QuerySet or list of User objects
            template: NotificationTemplate object
            context_dict_func: Function that takes user and returns context dict
        
        Returns:
            dict with counts of successful/failed deliveries
        """
        stats = {
            'email_sent': 0,
            'email_failed': 0,
            'sms_sent': 0,
            'sms_failed': 0
        }
        
        for user in users:
            context = context_dict_func(user)
            results = self.send_notification(user, template, context)
            
            if results['email']:
                if results['email'].status == 'sent':
                    stats['email_sent'] += 1
                else:
                    stats['email_failed'] += 1
            
            if results['sms']:
                if results['sms'].status == 'sent':
                    stats['sms_sent'] += 1
                else:
                    stats['sms_failed'] += 1
        
        return stats


# Helper functions for common notifications

def notify_absence(student, date):
    """Send absence notification to parents"""
    from .models import NotificationTemplate
    from accounts.models import Parent
    
    service = NotificationService()
    template = NotificationTemplate.objects.filter(
        category='absence',
        is_active=True
    ).first()
    
    if not template:
        logger.warning("No absence notification template found")
        return
    
    # Get parent users
    parents = Parent.objects.filter(
        student_relationships__student=student
    )
    
    for parent in parents:
        context = {
            'student_name': student.get_full_name(),
            'date': date.strftime('%d/%m/%Y'),
            'parent_name': parent.user_profile.user.get_full_name(),
        }
        service.send_notification(parent.user_profile.user, template, context)


def notify_grade_published(student, subject):
    """Notify student and parents when grades are published"""
    from .models import NotificationTemplate
    from accounts.models import Parent
    
    service = NotificationService()
    template = NotificationTemplate.objects.filter(
        category='grade',
        is_active=True
    ).first()
    
    if not template:
        logger.warning("No grade notification template found")
        return
    
    # Notify student
    context = {
        'student_name': student.get_full_name(),
        'subject': subject.subject_name,
    }
    service.send_notification(student.user_profile.user, template, context)
    
    # Notify parents
    parents = Parent.objects.filter(
        student_relationships__student=student
    )
    for parent in parents:
        context['parent_name'] = parent.user_profile.user.get_full_name()
        service.send_notification(parent.user_profile.user, template, context)


def notify_fee_due(student, amount, due_date):
    """Send fee payment reminder"""
    from .models import NotificationTemplate
    from accounts.models import Parent
    
    service = NotificationService()
    template = NotificationTemplate.objects.filter(
        category='fee',
        is_active=True
    ).first()
    
    if not template:
        logger.warning("No fee notification template found")
        return
    
    # Notify parents
    parents = Parent.objects.filter(
        student_relationships__student=student
    )
    
    for parent in parents:
        context = {
            'student_name': student.get_full_name(),
            'parent_name': parent.user_profile.user.get_full_name(),
            'amount': f'{amount:,.2f}',
            'due_date': due_date.strftime('%d/%m/%Y'),
        }
        service.send_notification(parent.user_profile.user, template, context)
