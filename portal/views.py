"""Portaal: ouder accordeert documenten (één-klik accord)."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from students.models import Student

from django.views.decorators.http import require_POST
from accounts.access import children_for
from .models import Document, DocumentAcknowledgement


@login_required
def documenten(request):
    """Alle documenten van eigen kind(ren) + accordeerstatus."""
    kinderen = children_for(request.user)
    documenten = Document.objects.filter(school=request.user.school, student__in=kinderen)
    geaccordeerd = {a.document_id for a in
                    DocumentAcknowledgement.objects.filter(ouder=request.user)}
    return render(request, 'portal/documenten.html',
                  {'documenten': documenten, 'geaccordeerd': geaccordeerd})


@login_required
@require_POST
def accorderen(request, document_id):
    """Ouder accordeert document voor eigen kind."""
    document = get_object_or_404(
        Document.objects.filter(school=request.user.school, student__in=children_for(request.user)),
        id=document_id)
    DocumentAcknowledgement.objects.get_or_create(document=document, ouder=request.user)
    messages.success(request, f'Document "{document.titel}" geaccordeerd.')
    return redirect('documenten')


@login_required
def download_document(request, document_id):
    from accounts.files import private_response
    document = get_object_or_404(Document.objects.filter(school=request.user.school,
        student__in=children_for(request.user)).exclude(file=''), pk=document_id)
    return private_response(document.file)
