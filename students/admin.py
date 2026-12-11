from django.contrib import admin
from .models import Student, StudentGuardian, PrivacyPreference


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('voornaam', 'achternaam', 'groep', 'actief')
    list_filter = ('groep', 'actief')
    search_fields = ('voornaam', 'achternaam', 'leerlingnummer')


admin.site.register(StudentGuardian)
admin.site.register(PrivacyPreference)
