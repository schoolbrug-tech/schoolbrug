from django import forms
from django.contrib.auth.forms import UserChangeForm, AdminUserCreationForm
from .models import AppUser
from .permissions import PORTAL_ACTIONS, default_portal_permissions

class PortalRightsMixin:
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        if not self.is_bound:
            self.initial['portal_permissions'] = self.instance.portal_permissions if self.instance.pk else default_portal_permissions()

class PortalUserChangeForm(PortalRightsMixin,UserChangeForm):
    portal_permissions = forms.MultipleChoiceField(choices=list(PORTAL_ACTIONS.items()),widget=forms.CheckboxSelectMultiple,required=False,label='Toegestane portaalfuncties',help_text='Voor leerkrachten en mentoren. School- en groepsafscherming blijven altijd gelden. Leiding en beheerders behouden alle portaalfuncties.')
    class Meta(UserChangeForm.Meta): model=AppUser

class PortalUserCreationForm(PortalRightsMixin,AdminUserCreationForm):
    portal_permissions = forms.MultipleChoiceField(choices=list(PORTAL_ACTIONS.items()),widget=forms.CheckboxSelectMultiple,required=False,label='Toegestane portaalfuncties')
    class Meta(AdminUserCreationForm.Meta): model=AppUser
