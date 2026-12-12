"""Portable Docker Compose backup. Does not remove previous backups.
Usage from the project directory: python deploy/backup.py /path/to/offline-backups
"""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import hashlib
import json

parser = argparse.ArgumentParser()
parser.add_argument('destination', type=Path)
args = parser.parse_args()
project = Path(__file__).resolve().parent.parent
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
target = args.destination.resolve() / ('schoolbrug-'+stamp+'.incomplete')
target.mkdir(parents=True, exist_ok=False)
base = ['docker', 'compose', '--project-directory', str(project)]
# Stop writers so database and media represent the same maintenance window.
subprocess.run(base+['stop','web'],check=True)
try:
    with (target/'database.dump').open('wb') as file:
        subprocess.run(base+['exec','-T','db','pg_dump','-U','schoolbrug','-d','schoolbrug','-Fc'],stdout=file,check=True)
    # Inspect the custom-format archive before declaring a backup complete.
    with (target/'database.dump').open('rb') as file:
        subprocess.run(base+['exec','-T','db','pg_restore','--list'], stdin=file, stdout=subprocess.DEVNULL, check=True)
    subprocess.run(base+['cp','web:/app/media',str(target/'media')],check=True)
    hashes = {}
    for path in target.rglob('*'):
        if path.is_file():
            digest = hashlib.sha256()
            with path.open('rb') as file:
                for block in iter(lambda: file.read(1024 * 1024), b''):
                    digest.update(block)
            hashes[path.relative_to(target).as_posix()] = digest.hexdigest()
    (target/'SHA256SUMS.json').write_text(json.dumps(hashes, indent=2), encoding='utf-8')
    (target/'README.txt').write_text('PostgreSQL custom-format dump + private media. Keep the matching .env and source version separately, encrypted. See BEHEERHANDLEIDING.md for restore.\n',encoding='utf-8')
    final = target.with_name(target.name.removesuffix('.incomplete'))
    target.rename(final)
    print(f'Back-up voltooid: {final}')
finally:
    subprocess.run(base+['start','web'],check=True)
