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
    'view_medical': 'Medische leerlinginformatie bekijken',
    'manage_pupils': 'Leerlingprofielfoto’s wijzigen (vereist ook profielinzage)',
    'view_pupils': 'Leerlingprofielen en contactinformatie bekijken',
    'share_documents': 'Vertrouwelijke documenten delen',
    'view_dossiers': 'Kinddossiers en resultaten bekijken (eigen groepen)',
    'manage_results': 'Resultaten in kinddossiers toevoegen en wijzigen (eigen groepen)',
    'manage_dossier_files': 'Documenten en foto’s in kinddossiers toevoegen (eigen groepen)',
}

def default_portal_permissions(): return [action for action in PORTAL_ACTIONS if action not in (
    'view_medical','manage_pupils','view_dossiers','manage_results','manage_dossier_files')]

def allowed_actions(user):
    if not user.is_authenticated: return set()
    if user.is_superuser or user.role in ('leiding','beheerder'): return set(PORTAL_ACTIONS)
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
