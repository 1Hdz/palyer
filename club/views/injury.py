# -*- coding: utf-8 -*-
"""球员伤病管理（原考勤管理）：伤停天数自动计算"""

from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST

from club import models
from club.forms import InjuryForm
from club.utils import jsonresp
from club.utils.perms import perm_check
from club.views.base import list_response, obj_detail

FIELDS = ['player', 'injury_type', 'body_part', 'injured_date', 'expected_return',
          'severity', 'status', 'note']


@perm_check('injury:list')
def injury_list(request):
    qs = models.Injury.objects.select_related('player', 'player__position').all()
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(Q(player__name__icontains=q) | Q(injury_type__icontains=q) | Q(body_part__icontains=q))
    status = request.GET.get('status', '').strip()
    if status.isdigit():
        qs = qs.filter(status=int(status))
    severity = request.GET.get('severity', '').strip()
    if severity.isdigit():
        qs = qs.filter(severity=int(severity))
    context = {
        'form': InjuryForm(),
        'modal_title': '新增伤病记录',
        'status_choices': models.Injury.STATUS_CHOICES,
        'severity_choices': models.Injury.SEVERITY_CHOICES,
        'active_count': models.Injury.objects.filter(status=1).count(),
    }
    return list_response(request, qs, 'club/injury_table.html', 'club/injury_list.html', context)


@perm_check('injury:add')
@require_POST
def injury_add(request):
    form = InjuryForm(data=request.POST)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    injury = form.save()
    return jsonresp.ok({'id': injury.pk}, '伤病记录已添加')


@perm_check('injury:edit')
@require_POST
def injury_edit(request, pk):
    injury = get_object_or_404(models.Injury, pk=pk)
    form = InjuryForm(data=request.POST, instance=injury)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    form.save()
    return jsonresp.ok({'id': injury.pk}, '伤病记录已更新')


@perm_check('injury:edit')
def injury_detail(request, pk):
    injury = get_object_or_404(models.Injury, pk=pk)
    return jsonresp.ok(obj_detail(injury, FIELDS, {
        'days_out': injury.days_out,
        'remaining_days': injury.remaining_days,
    }))


@perm_check('injury:delete')
@require_POST
def injury_delete(request, pk):
    injury = get_object_or_404(models.Injury, pk=pk)
    injury.delete()
    return jsonresp.ok(message='伤病记录已删除')
