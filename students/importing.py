"""Bounded CSV/XLSX parsing and transactional, school-scoped roster imports."""
import csv
import hashlib
import io
import zipfile
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from xml.etree.ElementTree import ParseError

from accounts.models import AppUser, LearningGroup, School
from .models import Student, StudentGuardian

MAX_ROWS = 1000
ALIASES = {
    'voornaam': 'voornaam', 'leerling_voornaam': 'voornaam',
    'achternaam': 'achternaam', 'leerling_achternaam': 'achternaam',
    'groep': 'groep', 'klas': 'groep', 'leerlingnummer': 'leerlingnummer',
    'ouder_email': 'ouder_email', 'ouder_e_mail': 'ouder_email',
    'ouder_voornaam': 'ouder_voornaam', 'ouder_achternaam': 'ouder_achternaam',
}
REQUIRED = {'voornaam', 'achternaam', 'groep', 'ouder_email'}


def text(value):
    if value is None:
        return ''
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def parse_roster(file):
    raw = file.read(5 * 1024 * 1024 + 1)
    if len(raw) > 5 * 1024 * 1024:
        raise ValueError('Het bestand mag maximaal 5 MB groot zijn.')
    extension = Path(file.name).suffix.lower()
    if extension == '.csv':
        try:
            contents = raw.decode('utf-8-sig')
        except UnicodeDecodeError:
            raise ValueError('Sla de CSV op als UTF-8 of gebruik een XLSX-bestand.')
        try:
            dialect = csv.Sniffer().sniff(contents[:4096], delimiters=',;\t')
        except csv.Error:
            dialect = csv.excel
        values = []
        for number, row in enumerate(csv.reader(io.StringIO(contents),dialect),1):
            if number > MAX_ROWS+1: raise ValueError(f'Importeer maximaal {MAX_ROWS} rijen tegelijk.')
            values.append(row)
    elif extension == '.xlsx':
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                entries = archive.infolist()
                if len(entries) > 1000 or sum(entry.file_size for entry in entries) > 40 * 1024 * 1024:
                    raise ValueError('Het uitgepakte Excel-bestand is te groot.')
                for entry in entries:
                    if entry.filename.endswith('.xml'):
                        xml = archive.read(entry).upper()
                        if b'<!DOCTYPE' in xml or b'<!ENTITY' in xml:
                            raise ValueError('Het Excel-bestand bevat niet-toegestane XML.')
            book = load_workbook(io.BytesIO(raw), read_only=True, data_only=True, keep_links=False)
            try:
                sheet = book.worksheets[0]
                if sheet.max_column and sheet.max_column > 32:
                    raise ValueError('Gebruik maximaal 32 kolommen in het eerste werkblad.')
                values = []
                for number, row in enumerate(sheet.iter_rows(values_only=True), 1):
                    if number > MAX_ROWS + 1:
                        raise ValueError(f'Importeer maximaal {MAX_ROWS} rijen tegelijk.')
                    values.append(list(row))
            finally:
                book.close()
        except (zipfile.BadZipFile, KeyError, IndexError, OSError, InvalidFileException, ParseError):
            raise ValueError('Dit is geen leesbaar XLSX-bestand.')
    else:
        raise ValueError('Kies een .xlsx-bestand of een UTF-8 .csv-bestand.')
    if not values:
        raise ValueError('Het bestand is leeg.')
    headers = [ALIASES.get(text(value).casefold().replace('-', '_').replace(' ', '_')) for value in values[0]]
    if len([h for h in headers if h]) != len(set(h for h in headers if h)):
        raise ValueError('Een kolom komt meerdere keren voor.')
    missing = REQUIRED - set(headers)
    if missing:
        raise ValueError('Verplichte kolommen ontbreken: ' + ', '.join(sorted(missing)))
    rows = []
    for number, values_row in enumerate(values[1:], 2):
        if not any(text(value) for value in values_row):
            continue
        if len(rows) >= MAX_ROWS:
            raise ValueError(f'Importeer maximaal {MAX_ROWS} rijen tegelijk.')
        row = {header: text(values_row[index]) if index < len(values_row) else ''
               for index, header in enumerate(headers) if header}
        row['ouder_email'] = row['ouder_email'].lower()
        row['_line'] = number
        rows.append(row)
    if not rows:
        raise ValueError('Het bestand bevat geen leerlingen.')
    return rows


def existing_student(school, row):
    if row.get('leerlingnummer'):
        matches = Student.objects.filter(school=school, leerlingnummer=row['leerlingnummer'])
    else:
        matches = Student.objects.filter(school=school, groep__naam=row['groep'],
                                         voornaam=row['voornaam'], achternaam=row['achternaam'])
    if matches.count() > 1:
        raise ValueError('Er zijn meerdere passende leerlingen. Los de dubbele registratie eerst op.')
    return matches.first()


def validate_rows(school, rows, create_groups=False, update_existing=False):
    errors = []
    seen = {}
    for row in rows:
        try:
            if any(not row.get(field) for field in REQUIRED):
                raise ValueError('Voornaam, achternaam, groep en ouder_email zijn verplicht.')
            for field, limit in [('voornaam', 100), ('achternaam', 100), ('groep', 100),
                                 ('ouder_voornaam', 100), ('ouder_achternaam', 100),
                                 ('ouder_email', 254), ('leerlingnummer', 30)]:
                if len(row.get(field, '')) > limit:
                    raise ValueError(f'{field} is langer dan {limit} tekens.')
            try:
                validate_email(row['ouder_email'])
            except ValidationError:
                raise ValueError('Het e-mailadres is ongeldig.')
            if not create_groups and not LearningGroup.objects.filter(school=school, naam=row['groep'],schoolyear__sealed_at__isnull=True).exists():
                raise ValueError('De groep bestaat niet; schakel groepen aanmaken in of maak de groep eerst aan.')
            parents = AppUser.objects.filter(school=school, email__iexact=row['ouder_email'])
            if parents.count() > 1:
                raise ValueError('Meerdere accounts gebruiken dit e-mailadres; los dit eerst op.')
            if parents.exclude(role__in=['ouder', 'verzorger']).exists():
                raise ValueError('Dit e-mailadres is al gekoppeld aan een medewerkersaccount.')
            student = existing_student(school, row)
            identity = (row['voornaam'], row['achternaam'], row['groep'])
            key = row.get('leerlingnummer') or identity
            if key in seen and seen[key] != identity:
                raise ValueError('Hetzelfde leerlingnummer heeft verschillende namen of groepen in dit bestand.')
            seen[key] = identity
            if student and not update_existing and (student.voornaam, student.achternaam, student.groep.naam) != identity:
                raise ValueError('Bestaande leerlinggegevens wijken af. Controleer het bestand of kies bewust voor bijwerken.')
        except ValueError as exc:
            errors.append(f"Regel {row['_line']}: {exc}")
    return errors


@transaction.atomic
def apply_roster(school, rows, create_groups=False, update_existing=False):
    School.objects.select_for_update().get(pk=school.pk)
    errors = validate_rows(school, rows, create_groups, update_existing)
    if errors:
        raise ValueError('\n'.join(errors[:20]))
    counts = {'students_created': 0, 'students_updated': 0, 'parents_created': 0,
              'groups_created': 0, 'links_created': 0}
    for row in rows:
        candidates=LearningGroup.objects.filter(school=school,naam=row['groep'],schoolyear__sealed_at__isnull=True)
        if candidates.count()>1:raise ValueError('Meerdere open groepen met deze naam: sluit het oude schooljaar af of gebruik een unieke groepsnaam.')
        group=candidates.first()
        created=group is None
        if group is None:group=LearningGroup.objects.create(school=school,naam=row['groep'])
        counts['groups_created'] += int(created)
        student = existing_student(school, row)
        if student is None:
            student = Student.objects.create(school=school, groep=group,
                voornaam=row['voornaam'], achternaam=row['achternaam'], leerlingnummer=row.get('leerlingnummer', ''))
            counts['students_created'] += 1
        elif update_existing and (student.voornaam, student.achternaam, student.groep_id) != (row['voornaam'], row['achternaam'], group.pk):
            student.voornaam, student.achternaam, student.groep = row['voornaam'], row['achternaam'], group
            student.save(update_fields=['voornaam', 'achternaam', 'groep', 'updated_at'])
            counts['students_updated'] += 1
        parent = AppUser.objects.filter(school=school, email__iexact=row['ouder_email']).first()
        if parent is None:
            username = 'ouder-' + hashlib.sha256(f"{school.pk}:{row['ouder_email']}".encode()).hexdigest()[:32]
            parent = AppUser(school=school, username=username, email=row['ouder_email'], role='ouder',
                voornaam=row.get('ouder_voornaam', ''), achternaam=row.get('ouder_achternaam', ''))
            parent.set_unusable_password()
            parent.save()
            counts['parents_created'] += 1
        _, created = StudentGuardian.objects.get_or_create(student=student, guardian=parent)
        counts['links_created'] += int(created)
    return counts
