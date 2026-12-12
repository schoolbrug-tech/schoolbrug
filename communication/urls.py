from django.urls import path

from . import views, parent_chat_admin, followup_views, questionnaire_views
from .push_test import test_notification

urlpatterns = [
    path('push/test/', test_notification, name='push_test'),
    path('formulieren/', questionnaire_views.form_list, name='questionnaire_list'),
    path('formulieren/nieuw/',questionnaire_views.create,name='questionnaire_create'),
    path('formulieren/<int:form_id>/',questionnaire_views.answer,name='questionnaire_answer'),
    path('formulieren/<int:form_id>/resultaten/',questionnaire_views.results,name='questionnaire_results'),
    path('formulieren/<int:form_id>/export/',questionnaire_views.export,name='questionnaire_export'),
    path('formulieren/<int:form_id>/sluiten/',questionnaire_views.close,name='questionnaire_close'),
    path('<int:thread_id>/bevestigen/',followup_views.confirm,name='confirm_message'),
    path('<int:thread_id>/bereik/',followup_views.receipt_status,name='receipt_status'),
    path('<int:thread_id>/herinneren/',followup_views.reminder,name='message_reminder'),
    path('ouderchat/groep/<int:group_id>/beheer/',parent_chat_admin.manage_parent_chat,name='manage_parent_chat'),
    path('ouderchat/groep/<int:group_id>/',views.open_parent_chat,name='open_parent_chat'),
    path('ouderchat/<int:chat_id>/verlaten/',views.leave_parent_chat,name='leave_parent_chat'),
    path('groepen/<int:group_id>/', views.group_feed, name='group_feed'),
    path('<int:thread_id>/actie/', views.thread_action, name='thread_action'),
    path('vertalen/<int:message_id>/', views.translate, name='translate_message'),
    path('push/config/', views.push_config, name='push_config'),
    path('push/registreren/', views.push_subscription, name='push_subscription'),
    path('push/stoppen/', views.push_unsubscribe, name='push_unsubscribe'),
    path('nieuw/', views.opstellen, name='opstellen'),
    path('bestand/<int:media_id>/', views.download_media, name='download_media'),
    path('', views.inbox, name='inbox'),
    path('<int:thread_id>/', views.thread_detail, name='thread_detail'),
    path('sturen/kind/<int:student_id>/', views.bericht_sturen, name='bericht_sturen'),
]
