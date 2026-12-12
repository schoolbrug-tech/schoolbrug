#!/usr/bin/env python3
"""Guided Docker Compose setup on Windows, Linux and macOS. No third-party Python packages."""
import argparse
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
from contextlib import contextmanager
from deploy.updater import (STATE_FILE, latest_release, git_update_plan, apply_git_update,
    container_status, deployment_current, backup_before_update, save_state, install_missing_tools)

ROOT = Path(__file__).resolve().parent


def hostname(value):
    value = value.strip().lower().rstrip('.')
    if len(value) > 253 or not re.fullmatch(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}', value):
        raise ValueError('Gebruik een domeinnaam zonder https://, pad of poort / Use a hostname without scheme, path or port.')
    if value.endswith(('.example', '.invalid', '.test', '.localhost')) or re.fullmatch(r'[0-9.]+', value):
        raise ValueError('Gebruik het echte schooldomein / Use the actual school domain.')
    return value


def run_docker(*args, capture=False):
    return subprocess.run(['docker', *args], cwd=ROOT, check=True, text=True,
                          capture_output=capture, timeout=900)


def prerequisites():
    if not shutil.which('docker'):
        raise RuntimeError('Docker ontbreekt / Docker is missing. Install Docker with Compose first.')
    version=run_docker('compose', 'version', '--short', capture=True).stdout.strip()
    match=re.match(r'v?(\d+)\.(\d+)',version)
    if not match or tuple(map(int,match.groups())) < (2,20):
        raise RuntimeError('Docker Compose 2.20 of nieuwer is vereist / Docker Compose 2.20+ required.')
    result = run_docker('info', '--format', '{{.OSType}}', capture=True)
    if result.stdout.strip() != 'linux':
        raise RuntimeError('Gebruik Linux-containers / Switch Docker to Linux containers.')
    if not (ROOT/'docker-compose.yml').is_file() or not (ROOT/'.env.example').is_file():
        raise RuntimeError('Start dit script vanuit een complete SchoolBrug-broncodeversie / A complete checkout is required.')


def configure(root, requested_host=None):
    path = root/'.env'
    if path.exists():
        values = {}
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if '=' in line and not line.lstrip().startswith('#'):
                key, value = line.split('=', 1)
                values[key.strip()] = value.strip().strip('\"\'')
        host = hostname(values.get('SCHOOLBRUG_HOST', ''))
        if requested_host and hostname(requested_host) != host:
            raise RuntimeError('Bestaande .env wordt niet overschreven / Existing .env will not be overwritten. Hostnames differ.')
        if len(values.get('DJANGO_SECRET_KEY', '')) < 50 or not values.get('DB_PASSWORD'):
            raise RuntimeError('Controleer de geheimen in de bestaande .env / Configure secrets in the existing .env first.')
        return host, False
    host = hostname(requested_host or input('Schooldomein / School hostname (e.g. ouders.yourschool.org): '))
    values = {'SCHOOLBRUG_HOST':host, 'DJANGO_SECRET_KEY':secrets.token_urlsafe(64),
              'DB_PASSWORD':secrets.token_urlsafe(48)}
    lines = (root/'.env.example').read_text(encoding='utf-8').splitlines()
    contents = '\n'.join(f'{line.split("=",1)[0]}={values[line.split("=",1)[0]]}'
                         if '=' in line and line.split('=',1)[0] in values else line for line in lines)+'\n'
    # Exclusive creation protects existing configuration, even on concurrent invocation.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as file:
        file.write(contents)
    return host, True


@contextmanager
def update_lock(root):
    path=root/'.schoolbrug-update.lock'
    try:
        descriptor=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    except FileExistsError:
        raise RuntimeError('Er loopt al een installatie, of een vorige is afgebroken. Controleer het proces vóór je .schoolbrug-update.lock verwijdert. / Another installer is active, or a stale lock requires administrator review.')
    try:
        with os.fdopen(descriptor,'w') as file:file.write(str(os.getpid()))
        yield
    finally:path.unlink(missing_ok=True)


def deploy(args):
    plan=None
    if not args.local:
        release=latest_release()
        plan=git_update_plan(ROOT,release)
        print(f"Gevonden release / Selected release: {plan['tag']}" + (' (pilot/prerelease)' if plan['prerelease'] else ''))
    host, created = configure(ROOT, args.host)
    print('.env aangemaakt met eigen willekeurige sleutels / Created .env with unique random secrets.' if created
          else 'Bestaande .env behouden / Existing .env preserved.')
    if os.name == 'nt':
        print('Beperk Windows-bestandsrechten op .env tot de bevoegde beheerder / Restrict .env using Windows file permissions.')
    print('DNS en bereikbaarheid van poorten 80/443 moeten al geregeld zijn / Configure DNS and port 80/443 reachability first.')
    print('SMTP en push blijven apart te configureren / Configure and test SMTP and push separately. See docs/.')
    run_docker('compose','config','--quiet')
    services=run_docker('compose','config','--services',capture=True).stdout.split()
    status=container_status(run_docker)
    force=args.refresh_images or bool(plan and plan['changed'])
    if deployment_current(ROOT,services,status,force=force):
        print(f'Alles actueel en gezond; niets opnieuw geïnstalleerd / Already current and healthy: https://{host}/')
        print('Voor een nog lege schoolinstallatie: docker compose exec web python manage.py begin_setup')
        return 0
    destination=Path(args.backup_dir).expanduser().resolve() if args.backup_dir else ROOT.parent/'schoolbrug-backups'
    backup=backup_before_update(ROOT,destination,status,run_docker)
    if backup:print(f'Back-up voltooid / Backup completed: {backup}')
    if plan:apply_git_update(ROOT,plan)
    # Keep an already enabled push worker enabled, without starting historical optional modules.
    from deploy.updater import load_state
    profiles=set(os.environ.get('COMPOSE_PROFILES','').split(','))
    for line in (ROOT/'.env').read_text(encoding='utf-8-sig').splitlines():
        if line.startswith('COMPOSE_PROFILES='):
            profiles.update(line.split('=',1)[1].strip().strip('\"\'').split(','))
    worker_wanted=(status.get('push-worker',{}).get('State')=='running'
                   or 'push-worker' in load_state(ROOT).get('extra_services',[]) or 'push' in profiles)
    extras=['push-worker'] if 'push-worker' in services and worker_wanted else []
    start=['web','db']+(['proxy'] if 'proxy' in services else [])+extras
    if args.refresh_images:
        pull=[name for name in ('db','proxy') if name in services]
        if pull:run_docker('compose','pull',*pull)
    try:
        run_docker('compose','build','--pull','web',*extras)
        run_docker('compose','up','--build','-d','--wait','--wait-timeout','180',*start)
    except subprocess.SubprocessError:
        # A failed migration is not automatically undone: restoring a DB needs deliberate review.
        run_docker('compose','--profile','*','stop','web',*extras)
        raise
    healthy=container_status(run_docker)
    if any(healthy.get(name,{}).get('State')!='running' for name in start):
        raise RuntimeError('Niet alle diensten draaien / Not all services are running.')
    save_state(ROOT,extras)
    result=run_docker('compose','exec','-T','web','python','manage.py','shell','-c',
        'from accounts.models import School,AppUser; print(int(School.objects.exists() or AppUser.objects.exists()))',capture=True)
    if result.stdout.strip().splitlines()[-1]=='1':
        print(f'Installatie actueel / Installation current: https://{host}/accounts/login/')
    else:
        print('Eenmalige installatiesleutel; deel deze niet / One-time setup key; keep private:')
        run_docker('compose','exec','-T','web','python','manage.py','begin_setup')
        print(f'Open https://{host}/accounts/setup/')
    print('Controleer HTTPS vanuit een ander netwerk / Verify HTTPS from outside the school network.')
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description='SchoolBrug installeren / Install SchoolBrug')
    parser.add_argument('--check', action='store_true', help='Alleen vereisten controleren / Check prerequisites only')
    parser.add_argument('--host', help='Schooldomein zonder https:// / School hostname without scheme')
    parser.add_argument('--prepare-only', action='store_true', help='Alleen .env voorbereiden / Prepare .env without starting containers')
    parser.add_argument('--local', action='store_true', help='Gebruik deze gecontroleerde broncode zonder GitHub op te halen / Deploy this reviewed checkout or ZIP without fetching a release')
    parser.add_argument('--install-tools', action='store_true', help='Ontbrekende Git/Docker via pakketbeheer installeren / Install missing Git/Docker via package manager')
    parser.add_argument('--yes', action='store_true', help='Bevestig installatie van ontbrekende hulpmiddelen / Confirm missing-tool installation')
    parser.add_argument('--backup-dir', help='Beveiligde back-upmap buiten de broncode / Protected backup directory outside the checkout')
    parser.add_argument('--refresh-images', action='store_true', help='Containerimages binnen de vastgelegde versies vernieuwen / Refresh container images within configured versions')
    args = parser.parse_args(argv)
    try:
        if args.install_tools and not args.check:install_missing_tools(yes=args.yes)
        prerequisites()
        print('Docker Compose en Linux-containers beschikbaar / Prerequisites OK.')
        if args.check:
            print('Niets gewijzigd / Nothing changed.')
            return 0
        if args.prepare_only:
            configure(ROOT,args.host)
            print('Volgende stap / Next step: docker compose up --build -d --wait')
            return 0
        with update_lock(ROOT):return deploy(args)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        # Do not echo captured container configuration or secrets from subprocess errors.
        print(f'Installatie gestopt / Installation stopped: {error}', file=sys.stderr)
        print('Bestaande volumes en configuratie blijven behouden. Zie docs/ voor de handmatige route. / Existing volumes and config are retained.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
