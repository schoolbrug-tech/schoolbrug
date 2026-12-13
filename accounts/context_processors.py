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
    section = 'school' if name in ('school_information','school_information_edit') else 'home' if name in ('home','parent_portal','staff_portal','group_feed','medical_overview','medical_propose','medical_edit','medical_revision','medical_history','medical_access_history','medical_queue','medical_legacy','child_portal','emergency_create','emergency_edit','student_profile','edit_student_details','edit_guardian_contact','student_dossier','student_result_create','student_result_edit','dossier_file_upload','dossier_visibility','class_results') else 'agenda' if request.path.startswith(('/agenda/','/activiteiten/','/gesprekken/')) else 'messages' if request.path.startswith('/berichten/') else 'settings'
    actions = allowed_actions(user)
    dossier_staff = user.is_superuser or user.role in ('leerkracht', 'mentor', 'beheerder')
    kwargs=request.resolver_match.kwargs if request.resolver_match else {}
    child_id=kwargs.get('student_id') if name!='child_portal' else None
    from .access import children_for,students_for_staff
    choices=students_for_staff(user) if is_staff(user) and 'view_pupils' in actions else children_for(user) if not is_staff(user) else []
    section_child='health' if '/gezondheid/' in request.path else 'records' if '/dossier/' in request.path else 'contacts' if '/noodcontact/' in request.path else 'overview'
    return {'nav_child_id':child_id,'nav_child_choices':choices if child_id else [],'child_section':section_child,
        'nav_health':('view_medical' in actions) if is_staff(user) else user.school.portal_options.get('medical',True),
        'nav_records':(dossier_staff and {'view_pupils','view_dossiers'}<=actions) if is_staff(user) else user.school.portal_options.get('records',True),
        'nav_contacts':is_staff(user) or user.school.portal_options.get('emergency',True),
        'show_records':is_staff(user) or user.school.portal_options.get('records',True),'can_view_dossiers': dossier_staff and {'view_pupils', 'view_dossiers'} <= actions,
        'schoolbrug_version': VERSION, 'agenda_unread_count': unseen_count(user), 'portal_actions': actions, 'active_section': section, 'nav_groups': groups_for(user), 'is_staff': is_staff(user), 'unread_count': user.thread_ontvangers.filter(
        thread__in=user_threads(user), read_at__isnull=True).count()}
