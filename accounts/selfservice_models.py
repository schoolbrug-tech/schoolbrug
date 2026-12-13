from django.db import models
from .models import AppUser, School


class FeedbackReport(models.Model):
    school=models.ForeignKey(School,on_delete=models.CASCADE)
    user=models.ForeignKey(AppUser,on_delete=models.SET_NULL,null=True)
    body=models.TextField(max_length=2000)
    created_at=models.DateTimeField(auto_now_add=True)
    reviewed_at=models.DateTimeField(null=True,blank=True)


class ClosureRequest(models.Model):
    school=models.ForeignKey(School,on_delete=models.CASCADE)
    user=models.ForeignKey(AppUser,on_delete=models.CASCADE)
    reason=models.CharField(max_length=1000,blank=True)
    status=models.CharField(max_length=12,choices=[('pending','In behandeling'),('closed','Account gesloten'),('declined','Niet uitgevoerd'),('withdrawn','Ingetrokken')],default='pending')
    decision=models.CharField(max_length=2000,blank=True)
    reviewed_by=models.ForeignKey(AppUser,on_delete=models.SET_NULL,null=True,blank=True,related_name='+')
    created_at=models.DateTimeField(auto_now_add=True)
    reviewed_at=models.DateTimeField(null=True,blank=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['user'],condition=models.Q(status='pending'),name='one_pending_closure')]


class ExternalIdentity(models.Model):
    user=models.ForeignKey(AppUser,on_delete=models.CASCADE)
    provider=models.CharField(max_length=12,choices=[('google','Google'),('microsoft','Microsoft')])
    issuer=models.CharField(max_length=250)
    subject=models.CharField(max_length=255)
    active=models.BooleanField(default=True)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['issuer','subject'],name='unique_external_identity')]
