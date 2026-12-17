# -*- coding: utf-8 -*-
"""赛程管理（原任务管理）：业务记录，创建人自动取登录账号"""

from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST

from club import models
from club.forms import ScheduleForm
from club.utils import jsonresp
from club.utils.perms import perm_check
from club.views.base import list_response, obj_detail

FIELDS = ['tournament', 'round_name', 'opponent', 'home_away', 'match_time', 'venue',
          'status', 'our_score', 'opp_score', 'note']


@perm_check('schedule:list')
def schedule_list(request):
    qs = models.Schedule.objects.select_related('tournament', 'created_by').all()
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(Q(opponent__icontains=q) | Q(venue__icontains=q) | Q(round_name__icontains=q))
    status = request.GET.get('status', '').strip()
    if status.isdigit():
        qs = qs.filter(status=int(status))
    tournament_id = request.GET.get('tournament', '').strip()
    if tournament_id.isdigit():
        qs = qs.filter(tournament_id=int(tournament_id))
    context = {
        'form': ScheduleForm(),
        'modal_title': '新增赛程',
        'tournaments': models.Tournament.objects.all(),
        'status_choices': models.Schedule.STATUS_CHOICES,
        'finished_count': models.Schedule.objects.filter(status=3).count(),
    }
    return list_response(request, qs, 'club/schedule_table.html', 'club/schedule_list.html', context)


@perm_check('schedule:add')
@require_POST
def schedule_add(request):
    form = ScheduleForm(data=request.POST)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    schedule = form.save(commit=False)
    info = request.session.get('info') or {}
    schedule.created_by = models.Admin.objects.filter(pk=info.get('id')).first()
    schedule.save()
    return jsonresp.ok({'id': schedule.pk}, '赛程已创建')


@perm_check('schedule:edit')
@require_POST
def schedule_edit(request, pk):
    schedule = get_object_or_404(models.Schedule, pk=pk)
    form = ScheduleForm(data=request.POST, instance=schedule)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    form.save()
    return jsonresp.ok({'id': schedule.pk}, '赛程已更新')


@perm_check('schedule:edit')
def schedule_detail(request, pk):
    schedule = get_object_or_404(models.Schedule, pk=pk)
    return jsonresp.ok(obj_detail(schedule, FIELDS, {
        'opponent_label': schedule.opponent,
        'result': schedule.result,
        'score_text': schedule.score_text,
    }))


@perm_check('schedule:delete')
@require_POST
def schedule_delete(request, pk):
    schedule = get_object_or_404(models.Schedule, pk=pk)
    schedule.delete()
    return jsonresp.ok(message='赛程已删除')
