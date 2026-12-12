"""Conservative release updates: no resets, no volume replacement, backup before deployment."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from datetime import datetime, timezone
from urllib.request import Request, urlopen

REPOSITORY = 'https://github.com/schoolbrug-tech/schoolbrug.git'
RELEASES_API = 'https://api.github.com/repos/schoolbrug-tech/schoolbrug/releases?per_page=100'
STATE_FILE = '.schoolbrug-installation.json'
SOURCE_DIRS = {'accounts','students','communication','absences','activities','conversations','agenda','portal',
               'config','templates','static','deploy','docs','.github'}
ROOT_FILES = {'install.py','manage.py','Dockerfile','docker-compose.yml','.env.example','.dockerignore',
              '.gitignore','.gitattributes','LICENSE','requirements.txt','requirements-lock.txt'}


def run_git(root, *args):
    return subprocess.run(['git', *args], cwd=root, check=True, capture_output=True, text=True, timeout=180).stdout.strip()


def latest_release():
    request = Request(RELEASES_API, headers={'User-Agent':'SchoolBrug-installer', 'Accept':'application/vnd.github+json'})
    with urlopen(request, timeout=20) as response:
        releases = json.load(response)
    candidates=[]
    for release in releases:
        match=re.fullmatch(r'v(\d+)\.(\d+)(?:\.(\d+))?', release.get('tag_name',''))
        if match and not release.get('draft') and release.get('published_at'):
            candidates.append((tuple(int(v or 0) for v in match.groups()), release))
    if not candidates:
        raise RuntimeError('Geen gepubliceerde genummerde release gevonden / No published numbered release found.')
    return max(candidates, key=lambda row:row[0])[1]


def git_update_plan(root, release, repository=REPOSITORY):
    if not (root/'.git').exists():
        raise RuntimeError('Automatische broncode-updates vereisen een Git-checkout. Gebruik --local voor een gecontroleerd ZIP-bestand. / Automatic updates require a Git checkout; use --local for a reviewed ZIP.')
    if run_git(root,'status','--porcelain'):
        raise RuntimeError('Lokale broncodewijzigingen gevonden. Niets overschreven; sla je wijzigingen eerst op. / Local source changes found; nothing overwritten.')
    tag=release.get('tag_name','')
    if not re.fullmatch(r'v\d+\.\d+(?:\.\d+)?',tag):
        raise RuntimeError('Ongeldige release-tag / Invalid release tag.')
    # Fetch from the fixed project URL, never from an arbitrary configured origin.
    run_git(root,'fetch','--no-tags',repository,'refs/tags/'+tag)
    target=run_git(root,'rev-parse','FETCH_HEAD^{commit}')
    current=run_git(root,'rev-parse','HEAD')
    if current!=target:
        ancestor=subprocess.run(['git','merge-base','--is-ancestor',current,target],cwd=root,capture_output=True,timeout=30)
        if ancestor.returncode:
            raise RuntimeError('De release kan niet veilig vooruit worden bijgewerkt; geen reset of downgrade uitgevoerd. / Release is not a fast-forward; no reset or downgrade performed.')
    return {'tag':tag,'target':target,'current':current,'changed':current!=target,'prerelease':bool(release.get('prerelease'))}


def apply_git_update(root, plan):
    # Recheck after backup: an intervening local edit must not be overwritten.
    if run_git(root,'status','--porcelain') or run_git(root,'rev-parse','HEAD')!=plan['current']:
        raise RuntimeError('Broncode gewijzigd tijdens de update / Source changed during update.')
    if plan['changed']:
        run_git(root,'merge','--ff-only',plan['target'])


def fingerprint(root):
    digest=hashlib.sha256()
    paths=[path for path in root.iterdir() if path.is_file() and (path.name in ROOT_FILES or path.suffix=='.md')]
    for name in SOURCE_DIRS:
        if not (root/name).is_dir():continue
        for folder,dirs,files in os.walk(root/name,followlinks=False):
            dirs[:]=[d for d in dirs if d not in ('__pycache__','.git','.venv','staticfiles','media','_site','.jekyll-cache','.sass-cache') and not (Path(folder)/d).is_symlink()]
            paths.extend(Path(folder)/file for file in files if not file.endswith('.pyc') and file!='.jekyll-metadata')
    for path in sorted(paths):
        if path.is_symlink():continue
        relative=path.relative_to(root)
        digest.update(relative.as_posix().encode());digest.update(b'\0');digest.update(path.read_bytes());digest.update(b'\0')
    return digest.hexdigest()


def config_fingerprint(root):
    return hashlib.sha256((root/'.env').read_bytes()).hexdigest()


def load_state(root):
    try:
        state=json.loads((root/STATE_FILE).read_text(encoding='utf-8'))
        return state if isinstance(state,dict) else {}
    except (OSError,ValueError):return {}


def container_status(run_docker):
    response=run_docker('compose','--profile','*','ps','--all','--format','json',capture=True)
    raw=response.stdout.strip()
    if not raw:return {}
    try:
        entries=json.loads(raw)
        if isinstance(entries,dict):entries=[entries]
    except ValueError:
        entries=[json.loads(line) for line in raw.splitlines() if line.strip()]
    return {entry['Service']:entry for entry in entries if 'Service' in entry}


def deployment_current(root, services, status, force=False):
    if force:return False
    state=load_state(root)
    if state.get('source_hash')!=fingerprint(root) or state.get('config_hash')!=config_fingerprint(root):return False
    required={'web','db'} | ({'proxy'} if 'proxy' in services else set()) | set(state.get('extra_services',[]))
    for service in required:
        entry=status.get(service,{})
        if entry.get('State')!='running':return False
        if service in ('web','db') and entry.get('Health')!='healthy':return False
        if entry.get('Health') in ('unhealthy','starting'):return False
    return True


def backup_before_update(root, destination, status, run_docker):
    if 'db' not in status:return None
    if status['db'].get('State')!='running':
        raise RuntimeError('De bestaande database draait niet. Start deze eerst om een back-up te kunnen maken. / Start the existing database before updating so it can be backed up.')
    # Never silently deploy over an existing volume without a verified dump.
    if destination.resolve().is_relative_to(root.resolve()):
        raise RuntimeError('Kies een back-upmap buiten de broncodemap / Choose a backup directory outside the source checkout.')
    if status.get('push-worker',{}).get('State')=='running':
        run_docker('compose','--profile','*','stop','push-worker')
    subprocess.run([os.sys.executable,str(root/'deploy/backup.py'),str(destination),'--keep-stopped'],cwd=root,check=True,timeout=300)
    snapshots=sorted(path for path in destination.glob('schoolbrug-*') if path.is_dir() and not path.name.endswith('.incomplete'))
    if not snapshots:raise RuntimeError('Geen volledige back-up gevonden / No complete backup found.')
    snapshot=snapshots[-1]
    # Local-only configuration and the running image identities aid manual recovery.
    with os.fdopen(os.open(snapshot/'configuration.env',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as file:
        file.write((root/'.env').read_bytes())
    metadata={'images':{name:{key:entry.get(key) for key in ('Image','State','Health')} for name,entry in status.items()},
              'backup_before_deployment':True}
    if (root/'.git').exists():metadata['source_commit']=run_git(root,'rev-parse','HEAD')
    (snapshot/'update-context.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
    return snapshot


def save_state(root, extras):
    match=re.search(r"^VERSION\s*=\s*['\"]([^'\"]+)['\"]",(root/'config/version.py').read_text(encoding='utf-8'),re.M)
    state={'source_hash':fingerprint(root),'config_hash':config_fingerprint(root),'extra_services':extras,
           'version':match.group(1) if match else 'unknown','deployed_at':datetime.now(timezone.utc).isoformat()}
    temporary=root/(STATE_FILE+'.tmp')
    temporary.write_text(json.dumps(state,indent=2),encoding='utf-8')
    temporary.replace(root/STATE_FILE)


def install_missing_tools(yes=False):
    missing_git=not shutil.which('git')
    missing_docker=not shutil.which('docker')
    missing_compose=False
    if not missing_docker:
        missing_compose=subprocess.run(['docker','compose','version'],capture_output=True,timeout=20).returncode!=0
    if not (missing_git or missing_docker or missing_compose):
        print('Hulpmiddelen aanwezig; overgeslagen / Required tools are present; skipped.')
        return
    if not yes and input('Ontbrekende Git/Docker-hulpmiddelen installeren? / Install missing Git/Docker tools? [y/N]: ').lower() not in ('y','yes','j','ja'):
        raise RuntimeError('Installatie van hulpmiddelen overgeslagen / Tool installation declined.')
    if os.name=='nt':
        if not shutil.which('winget'):raise RuntimeError('WinGet ontbreekt; installeer Git en Docker Desktop handmatig / WinGet missing; install tools manually.')
        packages=(['Git.Git'] if missing_git else [])+(['Docker.DockerDesktop'] if missing_docker or missing_compose else [])
        for package in packages:
            subprocess.run(['winget','install','--id',package,'--exact','--source','winget'],check=True)
        # A newly installed app may not yet be present in this process's inherited PATH.
        for path in [Path(os.environ.get('ProgramFiles','C:/Program Files'))/'Git/cmd',
                     Path(os.environ.get('ProgramFiles','C:/Program Files'))/'Docker/Docker/resources/bin']:
            if path.is_dir():os.environ['PATH']=str(path)+os.pathsep+os.environ.get('PATH','')
    elif os.sys.platform=='darwin':
        if not shutil.which('brew'):raise RuntimeError('Homebrew ontbreekt; installeer Git en Docker Desktop handmatig / Homebrew missing; install tools manually.')
        if missing_git:subprocess.run(['brew','install','git'],check=True)
        if missing_docker or missing_compose:subprocess.run(['brew','install','--cask','docker-desktop'],check=True)
    elif os.sys.platform.startswith('linux') and shutil.which('apt-get'):
        distro={}
        for line in Path('/etc/os-release').read_text().splitlines():
            if '=' in line:
                key,value=line.split('=',1);distro[key]=value.strip('"')
        if distro.get('ID') not in ('ubuntu','debian'):
            raise RuntimeError('Deze Linux-distributie vraagt handmatige inrichting / Configure tools manually on this distribution.')
        prefix=[] if os.geteuid()==0 else ['sudo']
        subprocess.run(prefix+['apt-get','update'],check=True)
        packages=(['git'] if missing_git else [])+(['docker.io'] if missing_docker else [])
        if missing_docker or missing_compose:
            compose_package='docker-compose-v2' if distro['ID']=='ubuntu' else 'docker-compose'
            policy=subprocess.run(['apt-cache','policy',compose_package],check=True,capture_output=True,text=True,
                                  env=dict(os.environ,LC_ALL='C')).stdout
            candidate=re.search(r'Candidate:\s*(\S+)',policy)
            version=re.match(r'(?:\d+:)?(\d+)\.(\d+)',candidate.group(1)) if candidate else None
            if not version or tuple(map(int,version.groups())) < (2,20):
                raise RuntimeError('Deze pakketbronnen bieden geen Compose 2.20+. Richt Docker Compose eerst handmatig in. / These package sources lack Compose 2.20+; configure Docker Compose manually first.')
            packages.append(compose_package)
        subprocess.run(prefix+['apt-get','install','-y',*packages],check=True)
        subprocess.run(prefix+['systemctl','enable','--now','docker'],check=True)
    else:
        raise RuntimeError('Installeer Git en Docker Compose handmatig op dit systeem / Install Git and Docker Compose manually on this system.')
    print('Start Docker Desktop of regel toegang tot de Docker-service en voer de opdracht zo nodig opnieuw uit. / Start Docker Desktop or arrange Docker service access, then rerun if needed.')
