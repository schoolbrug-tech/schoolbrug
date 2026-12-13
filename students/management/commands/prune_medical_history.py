"""Explicit policy-driven cleanup; dry run by default, never deletes current records."""
from datetime import timedelta
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.db.models import OuterRef, Subquery
from students.medical_models import MedicalRevision, MedicalAccessLog


class Command(BaseCommand):
    help='Oude medische inzagelog en afgehandelde historie beperken. Kies termijnen volgens schoolbeleid; standaard alleen een telling.'

    def add_arguments(self,parser):
        parser.add_argument('--audit-days',type=int,required=True)
        parser.add_argument('--history-days',type=int,required=True)
        parser.add_argument('--school-id',type=int,required=True)
        parser.add_argument('--apply',action='store_true')
        parser.add_argument('--clear-reviewed-legacy',action='store_true')

    def handle(self,*args,**options):
        if min(options['audit_days'],options['history_days'],options['school_id'])<1:
            raise CommandError('Gebruik positieve termijnen en een geldig school-id.')
        from accounts.models import School
        if not School.objects.filter(pk=options['school_id']).exists(): raise CommandError('School niet gevonden.')
        now=timezone.now()
        with transaction.atomic():
            # Share the same per-pupil lock as proposal acceptance to preserve the latest decision.
            from students.models import Student
            pupils=list(Student.objects.select_for_update().filter(school_id=options['school_id']).order_by('pk'))
            latest=MedicalRevision.objects.filter(record_id=OuterRef('record_id'),status='accepted').order_by('-reviewed_at','-pk').values('pk')[:1]
            # SQL NULL comparison does not match records without an accepted version.
            from django.db.models import Q
            revisions=MedicalRevision.objects.filter(record__student__school_id=options['school_id'],
                status__in=['accepted','rejected'],reviewed_at__lt=now-timedelta(days=options['history_days']),redacted_at=None
                ).annotate(latest_accepted=Subquery(latest)).filter(Q(latest_accepted__isnull=True)|~Q(pk=Subquery(latest)))
            logs=MedicalAccessLog.objects.filter(student__school_id=options['school_id'],created_at__lt=now-timedelta(days=options['audit_days']))
            legacy=[p for p in pupils if p.medische_info and p.medical_records.filter(imported_legacy=True).exists() and
                    not p.medical_records.filter(imported_legacy=True,revisions__status='pending').exists()] if options['clear_reviewed_legacy'] else []
            self.stdout.write(f'Inzageregels: {logs.count()}; historische inhoud: {revisions.count()}; oorspronkelijke velden: {len(legacy)}.')
            if options['apply']:
                revisions.update(before={},proposed={},review_note='',redacted_at=now)
                logs.delete()
                Student.objects.filter(pk__in=[p.pk for p in legacy]).update(medische_info={})
                self.stdout.write('Schoolbeleid toegepast. Actuele gegevens en laatste overgenomen afhandeling zijn behouden; back-ups apart beheren.')
            else:self.stdout.write('Controle: niets gewijzigd. Gebruik --apply alleen volgens vastgesteld schoolbeleid.')
