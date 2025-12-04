from django.contrib import admin
from .models import AdmissionSession, Application, ApplicationDocument, ApplicationComment


@admin.register(AdmissionSession)
class AdmissionSessionAdmin(admin.ModelAdmin):
    """Admin interface for admission sessions"""
    
    list_display = [
        'name',
        'academic_year',
        'start_date',
        'end_date',
        'is_active',
        'is_open',
        'applications_count'
    ]
    
    list_filter = [
        'is_active',
        'academic_year',
        'start_date'
    ]
    
    search_fields = ['name', 'academic_year']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'academic_year')
        }),
        ('Dates', {
            'fields': ('start_date', 'end_date')
        }),
        ('Configuration', {
            'fields': ('is_active', 'max_applications', 'application_fee')
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    """Admin interface for applications"""
    
    list_display = [
        'application_number',
        'get_full_name',
        'session',
        'class_applied',
        'status',
        'submission_date',
        'reviewed_by'
    ]
    
    list_filter = [
        'status',
        'session',
        'class_applied',
        'gender',
        'submission_date'
    ]
    
    search_fields = [
        'application_number',
        'first_name',
        'last_name',
        'email',
        'parent_email'
    ]
    
    readonly_fields = [
        'application_number',
        'submission_date',
        'created_at',
        'updated_at'
    ]
    
    fieldsets = (
        ('Application Info', {
            'fields': ('session', 'application_number', 'status')
        }),
        ('Student Information', {
            'fields': (
                'first_name',
                'middle_name',
                'last_name',
                'date_of_birth',
                'gender',
                'nationality'
            )
        }),
        ('Contact Information', {
            'fields': (
                'email',
                'phone',
                'address',
                'city',
                'state',
                'postal_code'
            )
        }),
        ('Parent/Guardian', {
            'fields': (
                'parent_name',
                'parent_relationship',
                'parent_email',
                'parent_phone',
                'parent_occupation'
            )
        }),
        ('Academic Details', {
            'fields': (
                'class_applied',
                'previous_school',
                'previous_class'
            )
        }),
        ('Special Needs & Medical', {
            'fields': (
                'has_special_needs',
                'special_needs_description',
                'medical_conditions'
            ),
            'classes': ('collapse',)
        }),
        ('Review & Processing', {
            'fields': (
                'reviewed_by',
                'review_date',
                'review_notes',
                'interview_date',
                'interview_notes',
                'decision_date',
                'rejection_reason'
            ),
            'classes': ('collapse',)
        }),
    )
    
    date_hierarchy = 'submission_date'
    
    actions = ['approve_applications', 'reject_applications', 'mark_under_review']
    
    def approve_applications(self, request, queryset):
        """Bulk approve applications"""
        updated = queryset.update(status='approved', decision_date=timezone.now())
        self.message_user(request, f'{updated} applications approved.')
    approve_applications.short_description = "Approve selected applications"
    
    def reject_applications(self, request, queryset):
        """Bulk reject applications"""
        updated = queryset.update(status='rejected', decision_date=timezone.now())
        self.message_user(request, f'{updated} applications rejected.')
    reject_applications.short_description = "Reject selected applications"
    
    def mark_under_review(self, request, queryset):
        """Mark applications as under review"""
        updated = queryset.update(status='under_review')
        self.message_user(request, f'{updated} applications marked as under review.')
    mark_under_review.short_description = "Mark as under review"


@admin.register(ApplicationDocument)
class ApplicationDocumentAdmin(admin.ModelAdmin):
    """Admin interface for application documents"""
    
    list_display = [
        'application',
        'document_type',
        'file_name',
        'is_verified',
        'uploaded_at'
    ]
    
    list_filter = [
        'document_type',
        'is_verified',
        'uploaded_at'
    ]
    
    search_fields = [
        'application__application_number',
        'file_name',
        'description'
    ]
    
    readonly_fields = ['file_name', 'file_size', 'uploaded_at']
    
    raw_id_fields = ['application', 'verified_by']
    
    actions = ['verify_documents']
    
    def verify_documents(self, request, queryset):
        """Bulk verify documents"""
        from django.utils import timezone
        updated = queryset.update(
            is_verified=True,
            verified_by=request.user,
            verification_date=timezone.now()
        )
        self.message_user(request, f'{updated} documents verified.')
    verify_documents.short_description = "Verify selected documents"


@admin.register(ApplicationComment)
class ApplicationCommentAdmin(admin.ModelAdmin):
    """Admin interface for application comments"""
    
    list_display = [
        'application',
        'user',
        'comment_preview',
        'is_internal',
        'created_at'
    ]
    
    list_filter = [
        'is_internal',
        'created_at'
    ]
    
    search_fields = [
        'application__application_number',
        'comment'
    ]
    
    readonly_fields = ['created_at', 'updated_at']
    
    raw_id_fields = ['application', 'user']
    
    def comment_preview(self, obj):
        """Show preview of comment"""
        return obj.comment[:50] + '...' if len(obj.comment) > 50 else obj.comment
    comment_preview.short_description = 'Comment'
