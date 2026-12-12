import csv
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404,redirect,render
from django.views.decorators.http import require_POST
from accounts.permissions import portal_permission
from .access import user_threads
from .followup import require_manager,eligible_members
from .models import SchoolForm,MessageThread
from .questionnaires import QuestionnaireForm,QuestionSet,AnswerForm,publish,submit,display_answer


def scoped_form(user,form_id):
    forms = SchoolForm.objects.select_related('thread').filter(thread__school=user.school)
    if user.role != 'beheerder' and not user.is_superuser:
        forms = forms.filter(thread__in=user_threads(user))
    return get_object_or_404(forms, pk=form_id)


@login_required
@portal_permission('communicate_groups')
def create(request):
    form=QuestionnaireForm(request.POST if request.method=='POST' else None,user=request.user,initial={'group':request.GET.get('groep')})
    questions=QuestionSet(request.POST if request.method=='POST' else None,prefix='questions')
    if request.method=='POST' and form.is_valid() and questions.is_valid():
        rows=[row for row in questions.cleaned_data if row.get('prompt')]
        if form.cleaned_data['kind']=='poll' and (len(rows)!=1 or rows[0]['kind'] not in ('single','multiple','yesno')):
            form.add_error('kind','Een poll heeft precies één keuze- of ja/nee-vraag. Gebruik een formulier voor meerdere vragen.')
        else:
            try:questionnaire=publish(request.user,form.cleaned_data,rows)
            except ValueError as exc:form.add_error(None,str(exc))
            else:return redirect('questionnaire_results',form_id=questionnaire.pk)
    return render(request,'communication/questionnaire_create.html',{'form':form,'questions':questions})


@login_required
def answer(request,form_id):
    questionnaire=scoped_form(request.user,form_id)
    if request.user.role not in ('ouder','verzorger'):raise PermissionDenied
    previous=questionnaire.submissions.filter(user=request.user).first()
    questions=list(questionnaire.questions.all())
    form=AnswerForm(request.POST if request.method=='POST' else None,questions=questions,initial=previous.answers if previous else None)
    if not questionnaire.is_open:
        for field in form.fields.values():field.disabled=True
    if request.method=='POST' and form.is_valid():
        try:submit(request.user,questionnaire,form.cleaned_data)
        except ValueError as exc:form.add_error(None,str(exc))
        else:
            messages.success(request,'Je antwoorden zijn opgeslagen. Je kunt ze tot het sluitmoment wijzigen.')
            return redirect('questionnaire_answer',form_id=questionnaire.pk)
    response=render(request,'communication/questionnaire_answer.html',{'questionnaire':questionnaire,'form':form,'previous':previous})
    response['Cache-Control']='private, no-store'
    return response


def results_data(user,questionnaire):
    require_manager(user,questionnaire.thread)
    members=eligible_members(questionnaire.thread)
    questions=list(questionnaire.questions.all())
    submissions={entry.user_id:entry for entry in questionnaire.submissions.filter(user_id__in=[m.user_id for m in members]).select_related('user')}
    rows=[{'member':member,'submission':submissions.get(member.user_id),'answers':[
        display_answer(question,submissions[member.user_id].answers.get(f'q_{question.pk}')) if member.user_id in submissions else '' for question in questions]} for member in members]
    summaries=[]
    for question in questions:
        if question.kind not in ('single','multiple','yesno'):continue
        options=list(enumerate(question.options)) if question.kind!='yesno' else [('ja','Ja'),('nee','Nee')]
        counts=[]
        for key,label in options:
            count=0
            for entry in submissions.values():
                value=entry.answers.get(f'q_{question.pk}')
                selected=value if isinstance(value,list) else [value]
                if str(key) in selected:count+=1
            counts.append((label,count))
        summaries.append({'question':question,'counts':counts})
    return questions,rows,summaries


@login_required
def results(request,form_id):
    questionnaire=scoped_form(request.user,form_id)
    questions,rows,summaries=results_data(request.user,questionnaire)
    response=render(request,'communication/questionnaire_results.html',{'questionnaire':questionnaire,'questions':questions,'rows':rows,'summaries':summaries,
        'answered':sum(bool(row['submission']) for row in rows)})
    response['Cache-Control']='private, no-store'
    return response


def safe_cell(value):
    value=str(value or '')
    return "'"+value if value.lstrip().startswith(('=','+','-','@')) or value.startswith(('\t','\r','\n')) else value


@login_required
def export(request,form_id):
    questionnaire=scoped_form(request.user,form_id)
    questions,rows,_=results_data(request.user,questionnaire)
    response=HttpResponse(content_type='text/csv; charset=utf-8')
    from django.utils.text import slugify
    from django.utils import timezone
    name = slugify(questionnaire.thread.title)[:70] or 'formulier'
    response['Content-Disposition']=f'attachment; filename={name}-{timezone.localdate():%Y-%m-%d}.csv'
    response['Cache-Control']='private, no-store'
    response.write('\ufeff');writer=csv.writer(response)
    writer.writerow([safe_cell(value) for value in ['Ouder/verzorger','Ingediend op']+[q.prompt for q in questions]])
    for row in rows:
        values=[row['member'].user.get_full_name(),timezone.localtime(row['submission'].updated_at).strftime('%d-%m-%Y %H:%M') if row['submission'] else 'Nog niet gereageerd']+row['answers']
        writer.writerow([safe_cell(value) for value in values])
    return response


@login_required
@require_POST
def close(request,form_id):
    questionnaire=scoped_form(request.user,form_id)
    require_manager(request.user,questionnaire.thread)
    with transaction.atomic():
        MessageThread.objects.select_for_update().get(pk=questionnaire.thread_id)
        locked=SchoolForm.objects.select_for_update().get(pk=questionnaire.pk)
        locked.closed=True;locked.save(update_fields=['closed'])
    return redirect('questionnaire_results',form_id=questionnaire.pk)


@login_required
@portal_permission('communicate_groups')
def form_list(request):
    from django.core.paginator import Paginator
    forms = SchoolForm.objects.filter(thread__school=request.user.school).select_related('thread')
    if request.user.role != 'beheerder' and not request.user.is_superuser:
        forms = forms.filter(thread__in=user_threads(request.user))
    return render(request, 'communication/questionnaire_list.html', {
        'page': Paginator(forms.order_by('-pk'), 30).get_page(request.GET.get('page'))})
