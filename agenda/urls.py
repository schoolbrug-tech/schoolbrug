from django.urls import path

from . import views,import_views

urlpatterns = [
    path('importeren/',import_views.import_calendar,name='import_calendar'),
    path('feed/reset/', views.reset_feed, name='reset_feed'),
    path('', views.agenda_lijst, name='agenda_lijst_placeholder'),
    path('feed/<str:token>.ics', views.ical_feed, name='ical_feed'),
]
