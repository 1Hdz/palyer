# -*- coding: utf-8 -*-
"""管理员账户与角色权限"""

from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST

from club import models
from club.forms import AdminForm
from club.utils import jsonresp
from club.utils.encrypt import hash_password
from club.utils.perms import perm_check
from club.views.base import list_response, obj_detail


@perm_check('admin:list')
def admin_list(request):
    qs = models.Admin.objects.prefetch_related('roles').all()
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(Q(username__icontains=q))
    context = {
        'form': AdminForm(),
        'modal_title': '新增管理员',
        'roles': models.Role.objects.all(),
    }
    return list_response(request, qs, 'club/admin_table.html', 'club/admin_list.html', context, page_size=8)


@perm_check('admin:add')
@require_POST
def admin_add(request):
    form = AdminForm(data=request.POST)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    admin_obj = form.save(commit=False)
    admin_obj.password = hash_password(form.cleaned_data['password'])
    admin_obj.save()
    form.save_m2m()
    return jsonresp.ok({'id': admin_obj.pk}, '管理员「%s」已创建' % admin_obj.username)


@perm_check('admin:edit')
@require_POST
def admin_edit(request, pk):
    admin_obj = get_object_or_404(models.Admin, pk=pk)
    form = AdminForm(data=request.POST, instance=admin_obj)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    admin_obj = form.save(commit=False)
    if form.cleaned_data.get('password'):
        admin_obj.password = hash_password(form.cleaned_data['password'])
    admin_obj.save()
    form.save_m2m()
    return jsonresp.ok({'id': admin_obj.pk}, '管理员信息已更新')


@perm_check('admin:edit')
def admin_detail(request, pk):
    admin_obj = get_object_or_404(models.Admin, pk=pk)
    return jsonresp.ok(obj_detail(admin_obj, ['username', 'roles'], {
        'roles': list(admin_obj.roles.values_list('id', flat=True)),
    }))


@perm_check('admin:delete')
@require_POST
def admin_delete(request, pk):
    admin_obj = get_object_or_404(models.Admin, pk=pk)
    info = request.session.get('info') or {}
    if admin_obj.pk == info.get('id'):
        return jsonresp.fail(None, '不能删除当前登录账号')
    if models.Admin.objects.count() <= 1:
        return jsonresp.fail(None, '系统至少保留一个管理员账号')
    username = admin_obj.username
    admin_obj.delete()
    return jsonresp.ok(message='管理员「%s」已删除' % username)


@perm_check('admin:list')
def role_list(request):
    roles = models.Role.objects.prefetch_related('permissions').all()
    return list_response(request, roles, 'club/role_table.html', 'club/role_list.html', {
        'permission_total': models.Permission.objects.count(),
    }, page_size=6)
