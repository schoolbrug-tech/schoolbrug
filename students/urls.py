from django.urls import path

from . import views,import_views,dossier

urlpatterns = [
    path('dossier/<int:student_id>/', dossier.dossier, name='student_dossier'),
    path('dossier/<int:student_id>/resultaat/nieuw/', dossier.result_edit, name='student_result_create'),
    path('dossier/<int:student_id>/resultaat/<int:result_id>/', dossier.result_edit, name='student_result_edit'),
    path('dossier/<int:student_id>/bestand/toevoegen/', dossier.file_upload, name='dossier_file_upload'),
    path('dossier/bestand/<int:file_id>/', dossier.file_download, name='dossier_file_download'),
    path('dossier/<int:student_id>/<str:kind>/<int:entry_id>/zichtbaarheid/', dossier.visibility, name='dossier_visibility'),
    path('resultaten/groep/<int:group_id>/', dossier.class_results, name='class_results'),
    path('importeren/',import_views.import_roster,name='import_roster'),
    path('profiel/<int:student_id>/',views.student_profile,name='student_profile'),
    path('foto/<int:student_id>/',views.student_photo,name='student_photo'),
    path('foto/<int:student_id>/bewerken/',views.edit_student_photo,name='edit_student_photo'),
    path('kind/<int:student_id>/', views.privacy_instellingen, name='privacy_settings'),
]
