from django.contrib.auth.backends import ModelBackend


class SchoolBackend(ModelBackend):
    def authenticate(self,request,username=None,password=None,**kwargs):
        from .models import AppUser
        if username and '@' in username:
            matches=AppUser.objects.filter(email__iexact=username.strip(),is_active=True,actief=True,school__actief=True)
            if matches.count()==1:
                email_user=matches.get()
                if AppUser.objects.filter(username=username).exclude(pk=email_user.pk).exists():return None
                username=email_user.username
            elif matches.exists():
                AppUser().set_password(password or '')
                return None
        return super().authenticate(request,username=username,password=password,**kwargs)

    def user_can_authenticate(self, user):
        return super().user_can_authenticate(user) and user.actief and user.school.actief
