from django.contrib import admin
from .models import UserProfile, Student, Teacher, Staff, Parent, ParentStudentRelationship


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'user_type', 'gender', 'phone_number', 'created_at']
    list_filter = ['user_type', 'gender', 'blood_group']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'phone_number']
    date_hierarchy = 'created_at'


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['admission_number', 'get_full_name', 'current_class', 'section', 'academic_year', 'is_active']
    list_filter = ['current_class', 'section', 'academic_year', 'is_active']
    search_fields = ['admission_number', 'roll_number', 'user_profile__user__first_name', 'user_profile__user__last_name']
    date_hierarchy = 'admission_date'

    def get_full_name(self, obj):
        return obj.get_full_name()
    get_full_name.short_description = 'Nom Complet'


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ['employee_id', 'get_full_name', 'department', 'designation', 'is_class_teacher', 'join_date']
    list_filter = ['department', 'designation', 'is_class_teacher']
    search_fields = ['employee_id', 'user_profile__user__first_name', 'user_profile__user__last_name']
    date_hierarchy = 'join_date'

    def get_full_name(self, obj):
        return obj.get_full_name()
    get_full_name.short_description = 'Nom Complet'


@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    list_display = ['employee_id', 'get_full_name', 'department', 'designation', 'employment_type', 'is_active']
    list_filter = ['department', 'designation', 'employment_type', 'work_shift', 'is_active']
    search_fields = ['employee_id', 'user_profile__user__first_name', 'user_profile__user__last_name']
    date_hierarchy = 'join_date'

    def get_full_name(self, obj):
        return obj.user_profile.user.get_full_name()
    get_full_name.short_description = 'Nom Complet'


@admin.register(Parent)
class ParentAdmin(admin.ModelAdmin):
    list_display = ['get_full_name', 'occupation', 'company', 'is_primary_contact', 'notification_preference']
    list_filter = ['is_primary_contact', 'notification_preference']
    search_fields = ['user_profile__user__first_name', 'user_profile__user__last_name', 'occupation', 'company']

    def get_full_name(self, obj):
        return obj.user_profile.user.get_full_name()
    get_full_name.short_description = 'Nom Complet'


@admin.register(ParentStudentRelationship)
class ParentStudentRelationshipAdmin(admin.ModelAdmin):
    list_display = ['parent', 'student', 'relationship', 'is_primary_contact', 'is_emergency_contact', 'can_pickup']
    list_filter = ['relationship', 'is_primary_contact', 'is_emergency_contact', 'can_pickup']
    search_fields = ['parent__user_profile__user__first_name', 'student__user_profile__user__first_name']
