from django.contrib.auth import views as auth_views
from django.urls import path

from . import views, planning, portal_features, year_archive
from .login_codes import SchoolLoginView,verify_code
from .enrollment import enrollment
from .school_info import school_information, school_information_edit, school_logo
from . import onboarding, selfservice, external_login

urlpatterns = [
    path('login/extern/<str:provider>/',external_login.start,name='external_start'),
    path('login/extern/<str:provider>/callback/',external_login.callback,name='external_callback'),
    path('inrichten/aanmelding/',external_login.identities,name='external_identities'),
    path('hulp/',selfservice.help_page,name='help'),
    path('hulp/feedback/',selfservice.feedback,name='feedback'),
    path('account/sluiten/',selfservice.closure,name='account_closure'),
    path('inrichten/verzoeken/',selfservice.request_queue,name='request_queue'),
    path('account/foto/',selfservice.account_photo,name='account_photo'),
    path('account/foto/bekijken/',selfservice.own_photo,name='own_photo'),
    path('account/pincode/',selfservice.app_pin,name='app_pin'),
    path('account/ontgrendelen/',selfservice.app_unlock,name='app_unlock'),
    path('kind/<int:student_id>/',portal_features.child_portal,name='child_portal'),
    path('kind/<int:student_id>/noodcontact/nieuw/',portal_features.emergency_edit,name='emergency_create'),
    path('kind/<int:student_id>/noodcontact/<int:contact_id>/',portal_features.emergency_edit,name='emergency_edit'),
    path('wijzigingen/',portal_features.update_list,name='school_updates'),
    path('wijzigingen/<int:update_id>/gezien/',portal_features.update_seen,name='school_update_seen'),
    path('inrichten/portaal/',portal_features.portal_settings,name='portal_settings'),
    path('inrichten/jaar/<int:year_id>/koppeling/',year_archive.enrollment,name='year_archive_enrollment'),
    path('inrichten/jaar/<int:year_id>/archiveren/',year_archive.manage,name='year_archive_manage'),
    path('inrichten/archieftoegang/<int:grant_id>/intrekken/',year_archive.revoke,name='archive_revoke'),
    path('setup/', onboarding.first_setup, name='first_setup'),
    path('inrichten/', onboarding.dashboard, name='setup_dashboard'),
    path('inrichten/groepen/', onboarding.groups_manage, name='setup_groups'),
    path('inrichten/medewerkers/', onboarding.staff_manage, name='setup_staff'),
    path('inrichten/medewerkers/<int:user_id>/', onboarding.staff_manage, name='setup_staff_edit'),
    path('inrichten/uitnodigingen/', onboarding.invitations, name='setup_invitations'),
    path('inrichten/uitnodigingen/<int:user_id>/', onboarding.send_invitation, name='setup_invite'),
    path('inrichten/beveiliging/', onboarding.security, name='setup_security'),
    path('school/', school_information, name='school_information'),
    path('school/bewerken/', school_information_edit, name='school_information_edit'),
    path('school/logo/', school_logo, name='school_logo'),
    path('wachtwoord/herstellen/', auth_views.PasswordResetView.as_view(extra_context={'submit_label': 'Herstellink sturen'}), name='password_reset'),
    path('wachtwoord/verzonden/', auth_views.PasswordResetDoneView.as_view(), name='password_reset_done'),
    path('wachtwoord/instellen/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('wachtwoord/gereed/', auth_views.PasswordResetCompleteView.as_view(), name='password_reset_complete'),
    path('wachtwoord/wijzigen/', auth_views.PasswordChangeView.as_view(), name='password_change'),
    path('wachtwoord/gewijzigd/', auth_views.PasswordChangeDoneView.as_view(), name='password_change_done'),
    path('instellingen/', views.instellingen, name='instellingen'),
    path('plannen/<str:kind>/', planning.create, name='planning_create'),
    path('leerlingen/', planning.pupils, name='pupils'),
    path('login/',SchoolLoginView.as_view(),name='login'),
    path('login/code/',verify_code,name='login_code'),
    path('ouders/registreren/',enrollment,name='enrollment'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('', views.home, name='home'),
    path('ouders/', views.parent_portal, name='parent_portal'),
    path('staff/', views.staff_portal, name='staff_portal'),
]
