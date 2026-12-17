# -*- coding: utf-8 -*-
"""球员号码管理：球衣号码增删改查 + 占用情况"""

from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST

from club import models
from club.forms import JerseyForm
from club.utils import jsonresp
from club.utils.perms import perm_check
from club.views.base import list_response, obj_detail


@perm_check('jersey:list')
def jersey_list(request):
    qs = models.JerseyNumber.objects.select_related('player', 'player__position').all()
    q = request.GET.get('q', '').strip()
    if q.isdigit():
        qs = qs.filter(number=int(q))
    elif q:
        qs = qs.filter(Q(note__icontains=q) | Q(player__name__icontains=q))
    level = request.GET.get('level', '').strip()
    if level.isdigit():
        qs = qs.filter(level=int(level))
    context = {
        'form': JerseyForm(),
        'modal_title': '新增球衣号码',
        'level_choices': models.JerseyNumber.LEVEL_CHOICES,
        'free_count': models.JerseyNumber.objects.filter(player__isnull=True).count(),
        'used_count': models.JerseyNumber.objects.filter(player__isnull=False).count(),
    }
    return list_response(request, qs, 'club/jersey_table.html', 'club/jersey_list.html', context)


@perm_check('jersey:add')
@require_POST
def jersey_add(request):
    form = JerseyForm(data=request.POST)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    jersey = form.save()
    return jsonresp.ok({'id': jersey.pk}, '号码 No.%s 已添加' % jersey.number)


@perm_check('jersey:edit')
@require_POST
def jersey_edit(request, pk):
    jersey = get_object_or_404(models.JerseyNumber, pk=pk)
    form = JerseyForm(data=request.POST, instance=jersey)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    form.save()
    return jsonresp.ok({'id': jersey.pk}, '号码信息已更新')


@perm_check('jersey:edit')
def jersey_detail(request, pk):
    jersey = get_object_or_404(models.JerseyNumber, pk=pk)
    return jsonresp.ok(obj_detail(jersey, ['number', 'level', 'note']))


@perm_check('jersey:delete')
@require_POST
def jersey_delete(request, pk):
    jersey = get_object_or_404(models.JerseyNumber, pk=pk)
    if jersey.is_occupied:
        return jsonresp.fail(None, '号码 No.%s 正被 %s 使用，请先调整球员号码' % (jersey.number, jersey.owner.name))
    number = jersey.number
    jersey.delete()
    return jsonresp.ok(message='号码 No.%s 已删除' % number)
