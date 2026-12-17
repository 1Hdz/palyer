# -*- coding: utf-8 -*-
"""赛事列表（原城市列表）：Logo 图片上传 + 列表预览"""

from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST

from club import models
from club.forms import TournamentForm
from club.utils import jsonresp
from club.utils.perms import perm_check
from club.views.base import list_response, obj_detail


@perm_check('tournament:list')
def tournament_list(request):
    qs = models.Tournament.objects.all()
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(name__icontains=q) | qs.filter(full_name__icontains=q)
    level = request.GET.get('level', '').strip()
    if level.isdigit():
        qs = qs.filter(level=int(level))
    context = {
        'form': TournamentForm(),
        'modal_title': '新增赛事',
        'level_choices': models.Tournament.LEVEL_CHOICES,
        'match_total': models.Schedule.objects.count(),
    }
    return list_response(request, qs, 'club/tournament_table.html', 'club/tournament_list.html', context)


@perm_check('tournament:add')
@require_POST
def tournament_add(request):
    form = TournamentForm(data=request.POST, files=request.FILES)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    tournament = form.save()
    return jsonresp.ok({'id': tournament.pk, 'logo': tournament.logo.url if tournament.logo else ''},
                       '赛事「%s」已添加' % tournament.name)


@perm_check('tournament:edit')
@require_POST
def tournament_edit(request, pk):
    tournament = get_object_or_404(models.Tournament, pk=pk)
    form = TournamentForm(data=request.POST, files=request.FILES, instance=tournament)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    form.save()
    return jsonresp.ok({'id': tournament.pk, 'logo': tournament.logo.url if tournament.logo else ''},
                       '赛事信息已更新')


@perm_check('tournament:edit')
def tournament_detail(request, pk):
    tournament = get_object_or_404(models.Tournament, pk=pk)
    return jsonresp.ok(obj_detail(tournament, ['name', 'full_name', 'organizer', 'season', 'level', 'remark'], {
        'level_label': tournament.get_level_display(),
        'logo_url': tournament.logo.url if tournament.logo else '',
    }))


@perm_check('tournament:delete')
@require_POST
def tournament_delete(request, pk):
    tournament = get_object_or_404(models.Tournament, pk=pk)
    if tournament.schedules.exists():
        return jsonresp.fail(None, '该赛事下已有赛程，不能删除')
    if tournament.logo:
        tournament.logo.delete(save=False)
    tournament.delete()
    return jsonresp.ok(message='赛事已删除')
