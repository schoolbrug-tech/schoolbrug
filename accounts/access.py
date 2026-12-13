"""Shared school and group boundaries for every user-facing endpoint."""
from django.db.models import Q

from .models import LearningGroup

STAFF_ROLES = ('leerkracht', 'mentor', 'leiding', 'beheerder')


def is_staff(user):
    return user.role in STAFF_ROLES


def groups_for(user):
    groups = LearningGroup.objects.filter(school=user.school, school__actief=True,schoolyear__sealed_at__isnull=True)
    if not user.is_active or not user.actief:return groups.none()
    if user.role in ('leiding', 'beheerder'):
        return groups
    if is_staff(user):
        return groups.filter(
            id__in=user.rollen.filter(role__in=STAFF_ROLES).values('group_id'))
    return groups.filter(leerlingen__verzorgers__guardian=user,
                         leerlingen__actief=True, leerlingen__school=user.school).distinct()


def children_for(user):
    from students.models import Student
    return Student.objects.filter(school=user.school, school__actief=True,
                                  verzorgers__guardian=user, actief=True).distinct()


def students_for_staff(user):
    from students.models import Student
    if not is_staff(user):
        return Student.objects.none()
    return Student.objects.filter(school=user.school, groep__in=groups_for(user), actief=True)


def visible_group_items(queryset, user):
    if not is_staff(user) and not children_for(user).exists():
        return queryset.none()
    result=queryset.filter(school=user.school,school__actief=True)
    if queryset.model.__name__=='Activity':
        groups=groups_for(user)
        return result.filter(Q(groepen__in=groups)|Q(groepen__isnull=True,groep__in=groups)|Q(groepen__isnull=True,groep__isnull=True)).distinct()
    return result.filter(Q(groep__isnull=True)|Q(groep__in=groups_for(user)))
