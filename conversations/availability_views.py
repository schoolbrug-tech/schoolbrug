from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404,redirect,render
from accounts.access import groups_for
from accounts.permissions import portal_permission
from accounts.previews import load_preview,store_preview
from .availability import AvailabilityForm,publish_slots


@login_required
@portal_permission('manage_meetings')
def availability(request):
    key='pending_availability'
    if request.method=='POST' and request.POST.get('action')=='cancel':
        request.session.pop(key,None)
        return redirect('availability')
    if request.method=='POST' and request.POST.get('action')=='apply':
        preview=load_preview(request,key,request.POST.get('token',''))
        if not preview:
            messages.error(request,'Het voorbeeld is verlopen of vervangen. Maak een nieuw voorbeeld.')
            return redirect('availability')
        group=get_object_or_404(groups_for(request.user),pk=preview['group_id'])
        try:created,existing=publish_slots(request.user,group,preview['rows'])
        except ValueError as exc:messages.error(request,str(exc))
        else:
            request.session.pop(key,None)
            messages.success(request,f'{created} gesprekken gepubliceerd; {existing} bestaande tijdvakken behouden.')
            return redirect('tijdvakken')
        return render(request,'conversations/availability_preview.html',{'preview':preview})
    form=AvailabilityForm(request.POST if request.method=='POST' else None,user=request.user)
    if request.method=='POST' and form.is_valid():
        preview=store_preview(request,key,{'group_id':form.cleaned_data['group'].pk,'group_name':form.cleaned_data['group'].naam,'rows':form.cleaned_data['rows']})
        return render(request,'conversations/availability_preview.html',{'preview':preview})
    return render(request,'shared/form.html',{'form':form,'title':'Beschikbaarheid voor oudergesprekken','submit_label':'Tijdvakken controleren'})
