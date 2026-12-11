from django.urls import path

from . import views

urlpatterns = [
    path('bestand/<int:document_id>/', views.download_document, name='download_document'),
    path('', views.documenten, name='documenten'),
    path('accorderen/<int:document_id>/', views.accorderen, name='accorderen'),
]
