from .permissions import allowed_actions
from .access import is_staff, groups_for


def navigation(request):
    user = request.user
    if not user.is_authenticated:
        return {}
    from communication.access import user_threads
    from agenda.read_state import unseen_count
    name = request.resolver_match.url_name if request.resolver_match else ''
    section = 'school' if name in ('school_information','school_information_edit') else 'home' if name in ('home','parent_portal','staff_portal','group_feed') else 'agenda' if request.path.startswith(('/agenda/','/activiteiten/','/gesprekken/')) else 'messages' if request.path.startswith('/berichten/') else 'settings'
    return {'agenda_unread_count': unseen_count(user), 'portal_actions': allowed_actions(user), 'active_section': section, 'nav_groups': groups_for(user), 'is_staff': is_staff(user), 'unread_count': user.thread_ontvangers.filter(
        thread__in=user_threads(user), read_at__isnull=True).count()}
