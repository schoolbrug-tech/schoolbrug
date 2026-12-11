from django.contrib import admin
from .models import Absence


@admin.register(Absence)
class AbsenceAdmin(admin.ModelAdmin):
    list_display = ('student', 'datum', 'type', 'status', 'gemeld_door')
    list_filter = ('type', 'status')
