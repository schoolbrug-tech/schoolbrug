from django.contrib import admin
from .models import ConversationSlot, ConversationBooking


@admin.register(ConversationSlot)
class ConversationSlotAdmin(admin.ModelAdmin):
    list_display = ('groep', 'datum', 'start_tijd', 'eind_tijd', 'mentor')


admin.site.register(ConversationBooking)
