from django import forms
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404,redirect,render
from accounts.access import groups_for
from .class_chats import eligible_users,ensure_annual_chat,sync_members


@login_required
def manage_parent_chat(request,group_id):
    if request.user.role not in ('leiding','beheerder') and not request.user.is_superuser:raise PermissionDenied
    group=get_object_or_404(groups_for(request.user),pk=group_id)
    chat=ensure_annual_chat(group,request.user)
    if not chat:raise PermissionDenied('Stel eerst één geldig huidig schooljaar en de ouderchat voor deze klas in.')
    class MembershipForm(forms.Form):
        parent=forms.ModelChoiceField(queryset=eligible_users(chat),label='Gekoppelde ouder/verzorger')
        action=forms.ChoiceField(choices=[('add','Toevoegen / opnieuw toelaten'),('remove','Verwijderen uit ouderchat')],label='Actie')
    form=MembershipForm(request.POST if request.method=='POST' else None)
    if request.method=='POST' and form.is_valid():
        removed=form.cleaned_data['action']=='remove'
        chat.memberships.filter(user=form.cleaned_data['parent']).update(active=not removed,removed_by_school=removed)
        sync_members(chat)
        return redirect('manage_parent_chat',group_id=group.pk)
    return render(request,'communication/parent_chat_admin.html',{'form':form,'groep':group,'chat':chat,
        'members':chat.memberships.filter(user__in=eligible_users(chat)).select_related('user')})
