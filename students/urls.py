from django.urls import path

from . import views,import_views

urlpatterns = [
    path('importeren/',import_views.import_roster,name='import_roster'),
    path('profiel/<int:student_id>/',views.student_profile,name='student_profile'),
    path('foto/<int:student_id>/',views.student_photo,name='student_photo'),
    path('foto/<int:student_id>/bewerken/',views.edit_student_photo,name='edit_student_photo'),
    path('kind/<int:student_id>/', views.privacy_instellingen, name='privacy_settings'),
]
