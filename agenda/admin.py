from django.contrib import admin
from .models import AgendaItem, CalendarSubscription


@admin.register(AgendaItem)
class AgendaItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'school', 'groep', 'kind', 'start_tijd')
    list_filter = ('kind', 'school')


admin.site.register(CalendarSubscription)
