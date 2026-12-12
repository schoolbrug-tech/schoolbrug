from django.contrib.auth import views as auth_views
from django.urls import path

from . import views, planning
from .login_codes import SchoolLoginView,verify_code
from .enrollment import enrollment
from .school_info import school_information, school_information_edit, school_logo
from . import onboarding

urlpatterns = [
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
