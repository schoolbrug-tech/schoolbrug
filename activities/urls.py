from django.urls import path

from . import views,planning

urlpatterns = [
    path('<int:activity_id>/aanwezig/kind/<int:student_id>/',planning.attendance,name='activity_attendance'),
    path('afmelden/<int:activity_id>/kind/<int:student_id>/', views.afmelden, name='activity_afmelden'),
    path('', views.activiteitenlijst, name='activiteitenlijst'),
    path('aanmelden/<int:activity_id>/kind/<int:student_id>/',
         views.aanmelden, name='activity_aanmelden'),
    path('vrijwilligers/<int:request_id>/reageren/',
         views.vrijwilligers_reageren, name='vrijwilligers_reageren'),
    path('rooster/<int:activity_id>.csv', views.roster_export, name='activity_roster'),
]
