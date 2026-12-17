# -*- coding: utf-8 -*-
"""公告管理：发布人自动取当前登录账号"""

from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST

from club import models
from club.forms import NoticeForm
from club.utils import jsonresp
from club.utils.perms import perm_check
from club.views.base import list_response, obj_detail

FIELDS = ['title', 'content', 'is_top']


@perm_check('notice:list')
def notice_list(request):
    qs = models.Notice.objects.select_related('publisher').all()
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(content__icontains=q))
    context = {
        'form': NoticeForm(),
        'modal_title': '发布公告',
        'top_count': models.Notice.objects.filter(is_top=True).count(),
    }
    return list_response(request, qs, 'club/notice_table.html', 'club/notice_list.html', context, page_size=8)


@perm_check('notice:add')
@require_POST
def notice_add(request):
    form = NoticeForm(data=request.POST)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    notice = form.save(commit=False)
    info = request.session.get('info') or {}
    notice.publisher = models.Admin.objects.filter(pk=info.get('id')).first()
    notice.save()
    return jsonresp.ok({'id': notice.pk}, '公告已发布')


@perm_check('notice:edit')
@require_POST
def notice_edit(request, pk):
    notice = get_object_or_404(models.Notice, pk=pk)
    form = NoticeForm(data=request.POST, instance=notice)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    form.save()
    return jsonresp.ok({'id': notice.pk}, '公告已更新')


@perm_check('notice:edit')
def notice_detail(request, pk):
    notice = get_object_or_404(models.Notice, pk=pk)
    return jsonresp.ok(obj_detail(notice, FIELDS))


@perm_check('notice:delete')
@require_POST
def notice_delete(request, pk):
    notice = get_object_or_404(models.Notice, pk=pk)
    notice.delete()
    return jsonresp.ok(message='公告已删除')
