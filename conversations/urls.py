from django.urls import path

from . import views, availability_views

urlpatterns = [
    path('beschikbaarheid/',availability_views.availability,name='availability'),
    path('annuleren/<int:booking_id>/', views.annuleren, name='gesprek_annuleren'),
    path('', views.tijdvakken, name='tijdvakken'),
    path('boeken/<int:slot_id>/kind/<int:student_id>/', views.boeken, name='gesprek_boeken'),
    path('rooster/<int:slot_id>/', views.roster, name='gesprek_rooster'),
]
