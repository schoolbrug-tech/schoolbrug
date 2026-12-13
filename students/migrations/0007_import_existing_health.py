import json
import uuid
from django.db import migrations


def import_existing(apps,schema_editor):
    Student=apps.get_model('students','Student')
    Record=apps.get_model('students','MedicalRecord')
    Revision=apps.get_model('students','MedicalRevision')
    alias=schema_editor.connection.alias
    for student in Student.objects.using(alias).exclude(medische_info={}).iterator():
        if not student.medische_info or Record.objects.using(alias).filter(student_id=student.pk,imported_legacy=True).exists(): continue
        record=Record.objects.using(alias).create(student_id=student.pk,imported_legacy=True)
        Revision.objects.using(alias).create(record_id=record.pk,request_id=uuid.uuid4(),base_version=0,
            proposed={'category':'other','title':'Bestaande informatie controleren',
                'details':json.dumps(student.medische_info,ensure_ascii=False,indent=2),
                'instructions':'','location':'','times':'','parent_request':'unknown',
                'start':None,'end':None,'check_date':None,'active':True})


class Migration(migrations.Migration):
    dependencies=[('students','0006_legacy_health_marker')]
    # A rollback must not delete health information submitted after the upgrade.
    operations=[migrations.RunPython(import_existing,migrations.RunPython.noop)]
