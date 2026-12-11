from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from django.views.generic import TemplateView
from django.views.static import serve
from django.conf import settings
from accounts.source import source_archive
from .health import health

def instance_admin_access(request):
    return request.user.is_active and request.user.is_staff and request.user.is_superuser

admin.site.has_permission = instance_admin_access
# Keep the optional email challenge on the global admin login too.
def instance_admin_login(request,extra_context=None):
    from accounts.login_codes import SchoolLoginView
    return SchoolLoginView.as_view(extra_context=extra_context)(request)
admin.site.login = instance_admin_login

urlpatterns = [
    path('installeren/', TemplateView.as_view(template_name='accounts/install.html'), name='install_app'),
    path('healthz/', health, name='health'),
    path('broncode.zip', source_archive, name='source_archive'),
    path('service-worker.js', serve, {'path': 'service-worker.js', 'document_root': settings.BASE_DIR / 'static'}),
    path('', RedirectView.as_view(pattern_name='home', permanent=False)),
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('privacy/', include('students.urls')),
    path('absenties/', include('absences.urls')),
    path('berichten/', include('communication.urls')),
    path('activiteiten/', include('activities.urls')),
    path('gesprekken/', include('conversations.urls')),
    path('agenda/', include('agenda.urls')),
    path('portaal/', include('portal.urls')),
]
