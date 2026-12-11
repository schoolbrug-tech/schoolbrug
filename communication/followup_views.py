from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404,redirect,render
from django.views.decorators.http import require_POST
from .access import user_threads
from .followup import confirm_receipt,eligible_members,require_manager,remind


@login_required
@require_POST
def confirm(request,thread_id):
    thread=get_object_or_404(user_threads(request.user),pk=thread_id)
    try:confirm_receipt(request.user,thread)
    except ValueError as exc:messages.error(request,str(exc))
    else:messages.success(request,'Ontvangst bevestigd. Dit is geen toestemming voor een ander gebruiksdoel.')
    return redirect('thread_detail',thread_id=thread.pk)


@login_required
def receipt_status(request,thread_id):
    thread=get_object_or_404(user_threads(request.user),pk=thread_id)
    require_manager(request.user,thread)
    return render(request,'communication/receipt_status.html',{'thread':thread,'members':eligible_members(thread)})


@login_required
@require_POST
def reminder(request,thread_id):
    thread=get_object_or_404(user_threads(request.user),pk=thread_id)
    try:result=remind(request.user,thread,request.POST.get('purpose','confirmation'))
    except ValueError as exc:messages.error(request,str(exc))
    else:messages.success(request,f'Herinnering voor {result.target_count} nog niet reagerende ouders klaargezet. Push volgt hun meldingsvoorkeuren en ingestelde bezorgservice.')
    return redirect('receipt_status',thread_id=thread.pk)
