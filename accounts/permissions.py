"""Portal capabilities always remain bounded by school and group access."""
from functools import wraps
from django.core.exceptions import PermissionDenied

PORTAL_ACTIONS = {
    'communicate_personal': 'Persoonlijke berichten sturen',
    'communicate_groups': 'Groepsberichten en groepsgesprekken starten',
    'manage_agenda': 'Agenda-items aanmaken en importeren',
    'manage_activities': 'Activiteiten en vrijwilligersvragen beheren',
    'manage_meetings': 'Oudergesprekken plannen en roosters bekijken',
    'manage_absences': 'Absenties bekijken en verwerken',
    'view_medical': 'Gezondheid en afspraken bekijken (eigen leerlingen)',
    'submit_medical': 'Gezondheidsinformatie voorstellen (vereist medische inzage)',
    'review_medical': 'Medische wijzigingen doornemen en afhandelen (vereist medische inzage)',
    'manage_pupils': 'Basisgegevens en profielfoto’s van leerlingen wijzigen (vereist profielinzage)',
    'manage_contacts': 'Basiscontactgegevens van gekoppelde verzorgers wijzigen (eigen groepen)',
    'view_pupils': 'Leerlingprofielen en contactinformatie bekijken',
    'share_documents': 'Vertrouwelijke documenten delen',
    'view_dossiers': 'Kinddossiers en resultaten bekijken (eigen groepen)',
    'manage_results': 'Resultaten in kinddossiers toevoegen en wijzigen (eigen groepen)',
    'manage_dossier_files': 'Documenten en foto’s in kinddossiers toevoegen (eigen groepen)',
}

def default_portal_permissions(): return [action for action in PORTAL_ACTIONS if action not in (
    'view_medical','submit_medical','review_medical','manage_pupils','manage_contacts','view_dossiers','manage_results','manage_dossier_files')]

def allowed_actions(user):
    if not user.is_authenticated: return set()
    if user.is_superuser or user.role == 'beheerder': return set(PORTAL_ACTIONS)
    if user.role == 'leiding':
        medical={'view_medical','submit_medical','review_medical'}
        return (set(PORTAL_ACTIONS)-medical) | (set(user.portal_permissions or []) & medical)
    if user.role not in ('leerkracht','mentor'): return set()
    return set(user.portal_permissions or []) & set(PORTAL_ACTIONS)

def can(user, action): return action in allowed_actions(user)

def require_action(user, action):
    if not can(user,action): raise PermissionDenied('De beheerder heeft deze functie niet voor je ingeschakeld.')

def portal_permission(action):
    def decorate(view):
        @wraps(view)
        def wrapped(request,*args,**kwargs):
            require_action(request.user,action)
            return view(request,*args,**kwargs)
        return wrapped
    return decorate
