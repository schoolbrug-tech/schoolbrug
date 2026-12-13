"""Berichten, mededelingen en media.
Functie: communiceren (berichten/chats/mededelingen, foto's, vertaalkolom)."""
from django.db import models
from accounts.files import private_upload, validate_upload
from accounts.models import AppUser, School, LearningGroup
from students.models import Student


class MessageThread(models.Model):
    BERICHT = 'bericht'
    MEDEDELING = 'mededeling'
    NIEUWSBRIEF = 'nieuwsbrief'
    CHAT = 'chat'
    OUDERCHAT = 'ouderchat'
    KIND_CHOICES = [
        (BERICHT, 'Persoonlijk bericht'),
        (MEDEDELING, 'Mededeling'),
        (NIEUWSBRIEF, 'Nieuwsbrief'),
        (CHAT, 'Groepsgesprek'),
        (OUDERCHAT, 'Klasouderchat'),
    ]

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='threads')
    kind = models.CharField(max_length=20, choices=KIND_CHOICES, default=BERICHT)
    groep = models.ForeignKey(LearningGroup, on_delete=models.SET_NULL, null=True, blank=True)
    student = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True)
    created_by = models.ForeignKey(AppUser, on_delete=models.SET_NULL, null=True)
    schoolyear = models.ForeignKey('accounts.SchoolYear',on_delete=models.PROTECT,null=True,blank=True,related_name='threads')
    sealed_at = models.DateTimeField(null=True,blank=True)
    child_conversation = models.BooleanField(default=False)
    notification_category = models.CharField(max_length=12,blank=True)
    urgent = models.BooleanField(default=False)
    requires_confirmation = models.BooleanField(default=False)
    replies_paused = models.BooleanField(default=False)
    closed = models.BooleanField(default=False)
    title = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'berichtendraad'
        ordering = ['-created_at']

    def save(self,*args,**kwargs):
        if self._state.adding and not self.schoolyear_id:
            if self.groep_id:self.schoolyear_id=self.groep.schoolyear_id
            elif self.student_id:self.schoolyear_id=self.student.groep.schoolyear_id
        super().save(*args,**kwargs)

    def __str__(self):
        return self.title or f'{self.get_kind_display()} ({self.created_at:%d-%m-%Y})'


class Message(models.Model):
    thread = models.ForeignKey(MessageThread, on_delete=models.CASCADE, related_name='berichten')
    sender = models.ForeignKey(AppUser, on_delete=models.SET_NULL, null=True)
    body = models.TextField()
    edited_at = models.DateTimeField(null=True,blank=True)
    edit_version = models.PositiveIntegerField(default=0)
    translated_bodies = models.JSONField(default=dict, blank=True)  # {"en": ..., "tr": ...}
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['sent_at']

    def __str__(self):
        return f'{self.sender}: {self.body[:40]}'


class MessageRecipient(models.Model):
    thread = models.ForeignKey(MessageThread, on_delete=models.CASCADE, related_name='ontvangers')
    user = models.ForeignKey(AppUser, on_delete=models.CASCADE, related_name='thread_ontvangers')
    read_at = models.DateTimeField(null=True, blank=True)
    last_opened_at = models.DateTimeField(null=True,blank=True)
    confirmed_at = models.DateTimeField(null=True,blank=True)
    reminder_count = models.PositiveSmallIntegerField(default=0)
    last_reminded_at = models.DateTimeField(null=True,blank=True)
    archived = models.BooleanField(default=False)
    muted = models.BooleanField(default=False)

    class Meta:
        unique_together = [('thread', 'user')]

    def __str__(self):
        return f'{self.user} @ {self.thread}'


class MediaFile(models.Model):
    FOTO = 'foto'
    VIDEO = 'video'
    DOCUMENT = 'document'
    KIND_CHOICES = [(FOTO, 'Foto'), (VIDEO, 'Video'), (DOCUMENT, 'Document')]

    thread = models.ForeignKey(MessageThread, on_delete=models.SET_NULL, null=True, blank=True)
    student = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True)
    kind = models.CharField(max_length=20, choices=KIND_CHOICES, default=FOTO)
    file = models.FileField(upload_to=private_upload, validators=[validate_upload], blank=True)
    message = models.ForeignKey(Message, on_delete=models.CASCADE, null=True, blank=True, related_name='attachments')
    original_name = models.CharField(max_length=255, blank=True)
    byte_size = models.PositiveBigIntegerField(default=0)
    storage_key = models.CharField(max_length=500, blank=True)
    mime_type = models.CharField(max_length=100, blank=True)
    created_by = models.ForeignKey(AppUser, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self,*args,**kwargs):
        from pathlib import Path
        if self.file and not self.file._committed:
            name = Path(self.file.name.replace('\\', '/')).name
            self.original_name = ''.join(c for c in name if c.isprintable())[:255]
        if self.file and not self.file._committed and Path(self.file.name).suffix.lower() in ('.jpg','.jpeg','.png'):
            from students.photos import prepare_photo
            self.file=prepare_photo(self.file)
            self.kind=self.FOTO
            self.original_name=Path(self.original_name).stem + '.jpg'
        if self.file and not self.file._committed:
            types = {'.pdf':'application/pdf','.jpg':'image/jpeg','.jpeg':'image/jpeg','.png':'image/png','.mp4':'video/mp4','.webm':'video/webm'}
            self.mime_type=types.get(Path(self.file.name).suffix.lower(),'application/octet-stream')
            self.byte_size=self.file.size
        super().save(*args,**kwargs)

    def __str__(self):
        return f'{self.get_kind_display()} ({self.storage_key})'


class PushSubscription(models.Model):
    user = models.ForeignKey(AppUser, on_delete=models.CASCADE, related_name='push_subscriptions')
    endpoint = models.URLField(max_length=1000, unique=True)
    keys = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

class MessageReminder(models.Model):
    thread=models.ForeignKey(MessageThread,on_delete=models.CASCADE,related_name='reminders')
    created_by=models.ForeignKey(AppUser,on_delete=models.SET_NULL,null=True)
    purpose=models.CharField(max_length=20,choices=[('confirmation','Ontvangst bevestigen'),('response','Formulier beantwoorden')])
    created_at=models.DateTimeField(auto_now_add=True)
    target_count=models.PositiveIntegerField(default=0)


class PendingPush(models.Model):
    user = models.ForeignKey(AppUser, on_delete=models.CASCADE)
    message = models.ForeignKey(Message, on_delete=models.CASCADE)
    reminder = models.ForeignKey(MessageReminder,on_delete=models.CASCADE,null=True,blank=True,related_name='deliveries')
    due_at = models.DateTimeField()
    attempts = models.PositiveIntegerField(default=0)
    sent_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['user', 'message'],condition=models.Q(reminder__isnull=True),name='one_initial_push_per_message_user'),models.UniqueConstraint(fields=['user','reminder'],condition=models.Q(reminder__isnull=False),name='one_push_per_reminder_user')]


class ClassParentChat(models.Model):
    group = models.ForeignKey(LearningGroup,on_delete=models.CASCADE)
    schoolyear = models.ForeignKey('accounts.SchoolYear',on_delete=models.PROTECT,null=True,blank=True)
    archived = models.BooleanField(default=False)
    mode = models.CharField(max_length=20,choices=[('parents_only','Alleen ouders'),('with_teachers','Met leerkrachten')])
    thread = models.OneToOneField(MessageThread,on_delete=models.CASCADE,related_name='class_parent_chat')
    class Meta:
        constraints=[models.UniqueConstraint(fields=['group','schoolyear'],condition=models.Q(schoolyear__isnull=False),name='one_parent_chat_per_schoolyear'),models.UniqueConstraint(fields=['group','mode'],condition=models.Q(schoolyear__isnull=True),name='one_legacy_parent_chat_per_mode')]

class ClassChatMembership(models.Model):
    chat = models.ForeignKey(ClassParentChat,on_delete=models.CASCADE,related_name='memberships')
    user = models.ForeignKey(AppUser,on_delete=models.CASCADE)
    joined_at = models.DateTimeField(auto_now_add=True)
    active = models.BooleanField(default=True)
    removed_by_school = models.BooleanField(default=False)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['chat','user'],name='one_class_chat_membership')]


class SchoolForm(models.Model):
    thread=models.OneToOneField(MessageThread,on_delete=models.CASCADE,related_name='school_form')
    kind=models.CharField(max_length=10,choices=[('poll','Poll'),('form','Formulier')])
    closes_at=models.DateTimeField()
    closed=models.BooleanField(default=False)
    created_at=models.DateTimeField(auto_now_add=True)
    @property
    def is_open(self):
        from django.utils import timezone
        return not self.closed and not self.thread.closed and self.closes_at>timezone.now()


class FormQuestion(models.Model):
    form=models.ForeignKey(SchoolForm,on_delete=models.CASCADE,related_name='questions')
    position=models.PositiveSmallIntegerField()
    prompt=models.CharField(max_length=300)
    kind=models.CharField(max_length=20,choices=[('text','Kort antwoord'),('longtext','Lang antwoord'),('single','Eén keuze'),('multiple','Meerdere keuzes'),('yesno','Ja/nee')])
    required=models.BooleanField(default=True)
    options=models.JSONField(default=list,blank=True)
    class Meta:
        ordering=['position','pk']
        constraints=[models.UniqueConstraint(fields=['form','position'],name='one_form_question_position')]


class FormSubmission(models.Model):
    form=models.ForeignKey(SchoolForm,on_delete=models.CASCADE,related_name='submissions')
    user=models.ForeignKey(AppUser,on_delete=models.CASCADE)
    answers=models.JSONField(default=dict)
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['form','user'],name='one_form_submission_per_parent')]


class MessageCorrection(models.Model):
    message=models.ForeignKey(Message,on_delete=models.CASCADE,related_name='corrections')
    actor=models.ForeignKey(AppUser,on_delete=models.SET_NULL,null=True)
    before=models.TextField()
    after=models.TextField()
    receipt_snapshot=models.JSONField(default=dict,blank=True)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering=['-created_at','-pk']


class MessageReaction(models.Model):
    message=models.ForeignKey(Message,on_delete=models.CASCADE,related_name='thanks')
    user=models.ForeignKey(AppUser,on_delete=models.CASCADE)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['message','user'],name='one_thanks_per_user_message')]
