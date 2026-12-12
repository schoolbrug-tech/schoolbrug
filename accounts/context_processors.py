from .permissions import allowed_actions
from .access import is_staff, groups_for


def navigation(request):
    from config.version import VERSION
    user = request.user
    if not user.is_authenticated:
        return {'schoolbrug_version': VERSION}
    from communication.access import user_threads
    from agenda.read_state import unseen_count
    name = request.resolver_match.url_name if request.resolver_match else ''
    section = 'school' if name in ('school_information','school_information_edit') else 'home' if name in ('home','parent_portal','staff_portal','group_feed','student_profile','student_dossier','student_result_create','student_result_edit','dossier_file_upload','dossier_visibility','class_results') else 'agenda' if request.path.startswith(('/agenda/','/activiteiten/','/gesprekken/')) else 'messages' if request.path.startswith('/berichten/') else 'settings'
    actions = allowed_actions(user)
    dossier_staff = user.is_superuser or user.role in ('leerkracht', 'mentor', 'beheerder')
    return {'can_view_dossiers': dossier_staff and {'view_pupils', 'view_dossiers'} <= actions,
        'schoolbrug_version': VERSION, 'agenda_unread_count': unseen_count(user), 'portal_actions': actions, 'active_section': section, 'nav_groups': groups_for(user), 'is_staff': is_staff(user), 'unread_count': user.thread_ontvangers.filter(
        thread__in=user_threads(user), read_at__isnull=True).count()}
