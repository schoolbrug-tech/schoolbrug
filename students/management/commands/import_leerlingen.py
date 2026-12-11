from django.core.management.base import BaseCommand,CommandError
from accounts.models import School
from students.importing import parse_roster,validate_rows,apply_roster

class Command(BaseCommand):
    help='Importeer leerlingen/ouders uit XLSX of CSV; gebruikt dezelfde controles als de webimport.'
    def add_arguments(self,parser):
        parser.add_argument('--csv',required=True,help='Pad naar CSV of XLSX (historische optienaam)')
        parser.add_argument('--school')
        parser.add_argument('--create-groups',action='store_true')
        parser.add_argument('--update-existing',action='store_true')
    def handle(self,*args,**options):
        schools=School.objects.filter(naam=options['school']) if options['school'] else School.objects.all()
        if schools.count()!=1: raise CommandError('Kies precies één bestaande school met --school.')
        school=schools.get()
        try:
            with open(options['csv'],'rb') as file: rows=parse_roster(file)
            errors=validate_rows(school,rows,options['create_groups'],options['update_existing'])
            # CLI retains per-row error reporting; the browser requires a completely valid preview.
            invalid_lines={int(error.split(':',1)[0].split()[-1]) for error in errors}
            valid=[row for row in rows if row['_line'] not in invalid_lines]
            counts=apply_roster(school,valid,options['create_groups'],options['update_existing']) if valid else {'students_created':0}
        except (ValueError,OSError) as exc: raise CommandError(str(exc))
        self.stdout.write(f"Import klaar: {counts['students_created']} nieuwe leerlingen, {len(errors)} fouten.")
        for error in errors[:20]: self.stderr.write(error)
