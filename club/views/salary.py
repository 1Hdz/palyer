# -*- coding: utf-8 -*-
"""薪资管理：实发工资由 基本 + 奖金 - 扣款 自动计算"""

from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST

from club import models
from club.forms import SalaryForm
from club.utils import jsonresp
from club.utils.perms import perm_check
from club.views.base import list_response, obj_detail

FIELDS = ['player', 'month', 'base', 'bonus', 'deduction', 'remark']


@perm_check('salary:list')
def salary_list(request):
    qs = models.Salary.objects.select_related('player', 'player__jersey').all()
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(Q(player__name__icontains=q) | Q(month__icontains=q))
    month = request.GET.get('month', '').strip()
    if month:
        qs = qs.filter(month=month)
    context = {
        'form': SalaryForm(),
        'modal_title': '新增薪资记录',
        'months': list(models.Salary.objects.order_by('-month').values_list('month', flat=True).distinct()),
        'total_pay': qs.aggregate(total=Sum('total'))['total'] or 0,
    }
    return list_response(request, qs, 'club/salary_table.html', 'club/salary_list.html', context)


@perm_check('salary:add')
@require_POST
def salary_add(request):
    form = SalaryForm(data=request.POST)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    salary = form.save()
    return jsonresp.ok({'id': salary.pk, 'total': float(salary.total)}, '薪资记录已添加')


@perm_check('salary:edit')
@require_POST
def salary_edit(request, pk):
    salary = get_object_or_404(models.Salary, pk=pk)
    form = SalaryForm(data=request.POST, instance=salary)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    form.save()
    return jsonresp.ok({'id': salary.pk, 'total': float(salary.total)}, '薪资记录已更新')


@perm_check('salary:edit')
def salary_detail(request, pk):
    salary = get_object_or_404(models.Salary, pk=pk)
    return jsonresp.ok(obj_detail(salary, FIELDS, {'total': float(salary.total)}))


@perm_check('salary:delete')
@require_POST
def salary_delete(request, pk):
    salary = get_object_or_404(models.Salary, pk=pk)
    salary.delete()
    return jsonresp.ok(message='薪资记录已删除')
