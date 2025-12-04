"""
Utility functions for logging and audit trail
"""
import logging
from django.utils import timezone
from .models import AuditLog


# Get logger instances
logger = logging.getLogger('school_management')
security_logger = logging.getLogger('security')


def get_client_ip(request):
    """
    Extract client IP address from request.
    Handles proxies and load balancers.
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def get_user_agent(request):
    """Get user agent string from request"""
    return request.META.get('HTTP_USER_AGENT', '')


def log_action(user, action, description, request=None, **kwargs):
    """
    Log a user action to the audit trail.
    
    Args:
        user: User object or None for anonymous actions
        action: Action type (from AuditLog.ACTION_CHOICES)
        description: Human-readable description
        request: Django request object (optional)
        **kwargs: Additional fields (model_name, object_id, changes, etc.)
    
    Returns:
        AuditLog instance
    """
    # Prepare log data
    log_data = {
        'user': user if user and user.is_authenticated else None,
        'username': user.username if user and user.is_authenticated else 'Anonymous',
        'action': action,
        'description': description,
        'timestamp': timezone.now(),
        'success': kwargs.get('success', True),
        'error_message': kwargs.get('error_message', ''),
        'model_name': kwargs.get('model_name', ''),
        'object_id': kwargs.get('object_id', ''),
        'changes': kwargs.get('changes'),
    }
    
    # Add request context if available
    if request:
        log_data.update({
            'ip_address': get_client_ip(request),
            'user_agent': get_user_agent(request),
            'request_path': request.path,
            'request_method': request.method,
        })
    
    # Create audit log
    audit_log = AuditLog.objects.create(**log_data)
    
    # Also log to file
    logger.info(f"[{action}] {description} - User: {log_data['username']}")
    
    return audit_log


def log_security_event(user, event_type, description, request=None, success=True):
    """
    Log security-related events.
    
    Args:
        user: User object or username string
        event_type: Type of security event (LOGIN, LOGOUT, etc.)
        description: Description of the event
        request: Django request object
        success: Whether the event was successful
    """
    username = user.username if hasattr(user, 'username') else str(user)
    ip = get_client_ip(request) if request else 'Unknown'
    
    # Log to security log file
    security_logger.info(
        f"[{event_type}] {description} - User: {username} - IP: {ip} - Success: {success}"
    )
    
    # Log to audit trail
    return log_action(
        user if hasattr(user, 'is_authenticated') else None,
        event_type,
        description,
        request=request,
        success=success
    )


def log_model_change(user, instance, action, changes=None, request=None):
    """
    Log a model create/update/delete action.
    
    Args:
        user: User performing the action
        instance: Model instance being modified
        action: Action type (e.g., 'STUDENT_MODIFIED')
        changes: Dictionary of changes {field: {'old': old_val, 'new': new_val}}
        request: Django request object
    """
    model_name = instance.__class__.__name__
    object_id = str(instance.pk) if instance.pk else 'new'
    
    description = f"{action.replace('_', ' ').title()}: {model_name} {object_id}"
    
    return log_action(
        user=user,
        action=action,
        description=description,
        request=request,
        model_name=model_name,
        object_id=object_id,
        changes=changes
    )


def get_changes_dict(old_instance, new_instance, fields=None):
    """
    Compare two model instances and return a dictionary of changes.
    
    Args:
        old_instance: Original model instance
        new_instance: Modified model instance
        fields: List of field names to check (None = all fields)
    
    Returns:
        Dictionary: {field_name: {'old': old_value, 'new': new_value}}
    """
    changes = {}
    
    # Get fields to check
    if fields is None:
        fields = [f.name for f in new_instance._meta.fields]
    
    for field_name in fields:
        old_value = getattr(old_instance, field_name, None)
        new_value = getattr(new_instance, field_name, None)
        
        # Skip if values are the same
        if old_value == new_value:
            continue
        
        # Convert to string for JSON serialization
        changes[field_name] = {
            'old': str(old_value) if old_value is not None else None,
            'new': str(new_value) if new_value is not None else None,
        }
    
    return changes if changes else None


def log_data_export(user, export_type, description, request=None):
    """
    Log data export operations.
    
    Args:
        user: User performing export
        export_type: Type of export (CSV, PDF, etc.)
        description: Description of what was exported
        request: Django request object
    """
    return log_action(
        user=user,
        action='DATA_EXPORT',
        description=f"{export_type} Export: {description}",
        request=request
    )
