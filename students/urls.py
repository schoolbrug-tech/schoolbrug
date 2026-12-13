from django.urls import path

from . import views,import_views,dossier,medical

urlpatterns = [
    path('gezondheid/afhandelen/',medical.queue,name='medical_queue'),
    path('gezondheid/<int:student_id>/',medical.overview,name='medical_overview'),
    path('gezondheid/<int:student_id>/nieuw/',medical.propose,name='medical_propose'),
    path('gezondheid/<int:student_id>/gegeven/<int:record_id>/',medical.propose,name='medical_edit'),
    path('gezondheid/<int:student_id>/wijziging/<int:revision_id>/',medical.revision_detail,name='medical_revision'),
    path('gezondheid/<int:student_id>/historie/',medical.history,name='medical_history'),
    path('gezondheid/<int:student_id>/toegang/',medical.access_history,name='medical_access_history'),
    path('gezondheid/<int:student_id>/bestaand/',medical.legacy,name='medical_legacy'),
    path('dossier/<int:student_id>/', dossier.dossier, name='student_dossier'),
    path('dossier/<int:student_id>/resultaat/nieuw/', dossier.result_edit, name='student_result_create'),
    path('dossier/<int:student_id>/resultaat/<int:result_id>/', dossier.result_edit, name='student_result_edit'),
    path('dossier/<int:student_id>/bestand/toevoegen/', dossier.file_upload, name='dossier_file_upload'),
    path('dossier/bestand/<int:file_id>/', dossier.file_download, name='dossier_file_download'),
    path('dossier/<int:student_id>/<str:kind>/<int:entry_id>/zichtbaarheid/', dossier.visibility, name='dossier_visibility'),
    path('resultaten/groep/<int:group_id>/', dossier.class_results, name='class_results'),
    path('importeren/',import_views.import_roster,name='import_roster'),
    path('profiel/<int:student_id>/bewerken/',views.edit_student_details,name='edit_student_details'),
    path('profiel/<int:student_id>/verzorger/<int:guardian_id>/',views.edit_guardian_contact,name='edit_guardian_contact'),
    path('profiel/<int:student_id>/',views.student_profile,name='student_profile'),
    path('foto/<int:student_id>/',views.student_photo,name='student_photo'),
    path('foto/<int:student_id>/bewerken/',views.edit_student_photo,name='edit_student_photo'),
    path('kind/<int:student_id>/', views.privacy_instellingen, name='privacy_settings'),
]
