from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .admin_forms import PortalUserChangeForm, PortalUserCreationForm
from .models import School, SchoolYear, LearningGroup, AppUser, UserRoleAssignment, UserDevice


@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = ('naam', 'email_domein', 'actief')


@admin.register(LearningGroup)
class LearningGroupAdmin(admin.ModelAdmin):
    list_display = ('naam', 'school', 'schoolyear')


@admin.register(AppUser)
class AppUserAdmin(UserAdmin):
    form = PortalUserChangeForm
    add_form = PortalUserCreationForm
    fieldsets = UserAdmin.fieldsets + (("SchoolBrug", {"fields": ("school", "role", "voornaam", "achternaam", "telefoon", "adres", "postcode", "plaats", "taalpref", "actief", "portal_permissions")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("SchoolBrug", {"fields": ("school", "role", "voornaam", "achternaam", "email", "portal_permissions")}),)
    list_display = ('username', 'voornaam', 'achternaam', 'role', 'school', 'actief')
    list_filter = ('role', 'school', 'actief')
    search_fields = ('username', 'voornaam', 'achternaam')


@admin.register(UserRoleAssignment)
class UserRoleAssignmentAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'group')


admin.site.register(SchoolYear)
admin.site.register(UserDevice)


from .models import AuditEvent

@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    list_display=('created_at','actor','school','route','status_code')
    list_filter=('school','route','status_code')
    readonly_fields=('created_at','actor','school','route','target_ids','status_code')
    def has_add_permission(self,request): return False
    def has_change_permission(self,request,obj=None): return False
    def has_delete_permission(self,request,obj=None): return False
