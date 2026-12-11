from django.urls import path

from . import views

urlpatterns = [
    path('nieuw/', views.staff_bewerken, name='absence_staff_create'),
    path('bewerken/<int:absence_id>/', views.staff_bewerken, name='absence_staff_edit'),
    path('beter/<int:absence_id>/', views.beter_melden, name='absence_beter'),
    path('melden/kind/<int:student_id>/', views.absence_melden, name='absence_melden'),
    path('dagoverzicht/', views.dagoverzicht, name='dagoverzicht'),
    path('bevestigen/<int:absence_id>/', views.bevestigen, name='absence_bevestigen'),
]
