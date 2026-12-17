# -*- coding: utf-8 -*-
"""场上位置（基础档案模块）"""

from django.db.models import Count
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST

from club import models
from club.forms import PositionForm
from club.utils import jsonresp
from club.utils.perms import perm_check
from club.views.base import list_response, obj_detail


@perm_check('position:list')
def position_list(request):
    qs = models.Position.objects.annotate(player_count=Count('players')).all()
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(name__icontains=q) | qs.filter(code__icontains=q)
    zone = request.GET.get('zone', '').strip()
    if zone.isdigit():
        qs = qs.filter(zone=int(zone))
    context = {
        'form': PositionForm(),
        'modal_title': '新增场上位置',
        'zone_choices': models.Position.ZONE_CHOICES,
    }
    return list_response(request, qs, 'club/position_table.html', 'club/position_list.html', context)


@perm_check('position:add')
@require_POST
def position_add(request):
    form = PositionForm(data=request.POST)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    position = form.save()
    return jsonresp.ok({'id': position.pk}, '位置「%s」已添加' % position.name)


@perm_check('position:edit')
@require_POST
def position_edit(request, pk):
    position = get_object_or_404(models.Position, pk=pk)
    form = PositionForm(data=request.POST, instance=position)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    form.save()
    return jsonresp.ok({'id': position.pk}, '位置信息已更新')


@perm_check('position:edit')
def position_detail(request, pk):
    position = get_object_or_404(models.Position, pk=pk)
    return jsonresp.ok(obj_detail(position, ['name', 'code', 'zone', 'sort', 'remark']))


@perm_check('position:delete')
@require_POST
def position_delete(request, pk):
    position = get_object_or_404(models.Position, pk=pk)
    if position.players.exists():
        return jsonresp.fail(None, '该位置下还有球员，不能删除')
    name = position.name
    position.delete()
    return jsonresp.ok(message='位置「%s」已删除' % name)
