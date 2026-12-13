from django.contrib import admin
from .models import Student, StudentGuardian, PrivacyPreference


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    # Health content is only read through the separately authorized and audited module.
    exclude = ('medische_info',)
    list_display = ('voornaam', 'achternaam', 'groep', 'actief')
    list_filter = ('groep', 'actief')
    search_fields = ('voornaam', 'achternaam', 'leerlingnummer')

admin.site.register(StudentGuardian)
admin.site.register(PrivacyPreference)
