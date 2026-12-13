"""Offer the installed application source without configuration or school data."""
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from django.conf import settings
from django.http import HttpResponse

ROOT_FILES = {'ROADMAP.md','install.py','CHANGELOG.md','README.en.md','CONTRIBUTING.en.md','PRODUCTSTATUS.md','TESTPLAN-MOBIEL.md','LICENSE', 'DEPENDENCIES.md', 'CONTRIBUTING.md', 'SECURITY.md', 'README.md', 'requirements.txt', 'requirements-lock.txt', 'Dockerfile',
              'docker-compose.yml', '.env.example', '.dockerignore', '.gitignore', 'manage.py',
              'INSTALLATIEHANDLEIDING.md', 'BEHEERHANDLEIDING.md', 'GEBRUIKSGIDS.md', 'KWALITEIT-EN-TESTSTATUS.md'}
SOURCE_DIRS = {'docs','.github','accounts','students','communication','absences','activities','conversations','agenda','portal','config','templates','static','deploy'}
EXTENSIONS = {'.py','.html','.txt','.md','.json','.svg','.png','.jpg','.js','.css','.yml','.sh','.ps1'}

def source_archive(request):
    root = settings.BASE_DIR
    output = BytesIO()
    with ZipFile(output, 'w', ZIP_DEFLATED) as archive:
        for path in root.rglob('*'):
            relative = path.relative_to(root)
            if not path.is_file() or path.is_symlink(): continue
            if '__pycache__' in relative.parts or any(p.startswith('.') for p in relative.parts[1:]): continue
            if (len(relative.parts) == 1 and path.name in ROOT_FILES) or (
                len(relative.parts) > 1 and relative.parts[0] in SOURCE_DIRS and (path.suffix in EXTENSIONS or path.name == 'Caddyfile')):
                archive.write(path, 'schoolbrug/'+relative.as_posix())
    response = HttpResponse(output.getvalue(), content_type='application/zip')
    response['Content-Disposition'] = 'attachment; filename=schoolbrug-broncode.zip'
    response['Cache-Control'] = 'no-store'
    return response
