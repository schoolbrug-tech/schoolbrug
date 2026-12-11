from django.contrib import admin
from .models import MessageThread, Message, MessageRecipient, MediaFile


@admin.register(MessageThread)
class MessageThreadAdmin(admin.ModelAdmin):
    list_display = ('title', 'kind', 'school', 'groep', 'created_at')
    list_filter = ('kind',)


admin.site.register(Message)
admin.site.register(MessageRecipient)
admin.site.register(MediaFile)
