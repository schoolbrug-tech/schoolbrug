from django.contrib import admin
from .models import Document, DocumentAcknowledgement


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('titel', 'student', 'kind', 'created_at')
    list_filter = ('kind',)


admin.site.register(DocumentAcknowledgement)
