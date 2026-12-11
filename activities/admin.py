from django.contrib import admin
from .models import Activity, ActivitySignup, VolunteerRequest, VolunteerResponse


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    list_display = ('titel', 'groep', 'start_tijd', 'capaciteit')


admin.site.register(ActivitySignup)
admin.site.register(VolunteerRequest)
admin.site.register(VolunteerResponse)
