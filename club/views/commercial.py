# -*- coding: utf-8 -*-
"""球队商务合作（原订单管理）：状态流转 + 自动编号 + 登录人负责人"""

from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from club import models
from club.forms import CommercialForm
from club.utils import jsonresp
from club.utils.perms import perm_check
from club.views.base import list_response, obj_detail

FIELDS = ['partner', 'category', 'amount', 'status', 'sign_date', 'end_date', 'contact', 'player', 'note']


def _next_contract_no():
    year = timezone.localdate().year
    prefix = 'FCB-%s-' % year
    last = models.Commercial.objects.filter(contract_no__startswith=prefix).order_by('-contract_no').first()
    seq = 1
    if last:
        try:
            seq = int(last.contract_no.rsplit('-', 1)[1]) + 1
        except (IndexError, ValueError):
            seq = 1
    return '%s%04d' % (prefix, seq)


@perm_check('commercial:list')
def commercial_list(request):
    qs = models.Commercial.objects.select_related('player', 'owner').all()
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(Q(partner__icontains=q) | Q(contract_no__icontains=q) | Q(contact__icontains=q))
    status = request.GET.get('status', '').strip()
    if status.isdigit():
        qs = qs.filter(status=int(status))
    category = request.GET.get('category', '').strip()
    if category.isdigit():
        qs = qs.filter(category=int(category))
    context = {
        'form': CommercialForm(),
        'modal_title': '新增商务合作',
        'status_choices': models.Commercial.STATUS_CHOICES,
        'category_choices': models.Commercial.CATEGORY_CHOICES,
        'total_amount': qs.aggregate(total=Sum('amount'))['total'] or 0,
        'signed_count': models.Commercial.objects.filter(status__in=[2, 3, 4]).count(),
    }
    return list_response(request, qs, 'club/commercial_table.html', 'club/commercial_list.html', context)


@perm_check('commercial:add')
@require_POST
def commercial_add(request):
    form = CommercialForm(data=request.POST)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    commercial = form.save(commit=False)
    commercial.contract_no = _next_contract_no()
    info = request.session.get('info') or {}
    commercial.owner = models.Admin.objects.filter(pk=info.get('id')).first()
    commercial.save()
    return jsonresp.ok({'id': commercial.pk, 'contract_no': commercial.contract_no}, '合作项目已创建')


@perm_check('commercial:edit')
@require_POST
def commercial_edit(request, pk):
    commercial = get_object_or_404(models.Commercial, pk=pk)
    form = CommercialForm(data=request.POST, instance=commercial)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    form.save()
    return jsonresp.ok({'id': commercial.pk}, '合作项目已更新')


@perm_check('commercial:edit')
def commercial_detail(request, pk):
    commercial = get_object_or_404(models.Commercial, pk=pk)
    return jsonresp.ok(obj_detail(commercial, FIELDS, {
        'contract_no': commercial.contract_no,
        'status_label': commercial.get_status_display(),
        'category_label': commercial.get_category_display(),
    }))


@perm_check('commercial:delete')
@require_POST
def commercial_delete(request, pk):
    commercial = get_object_or_404(models.Commercial, pk=pk)
    commercial.delete()
    return jsonresp.ok(message='合作项目已删除')
