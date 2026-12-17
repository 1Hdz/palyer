# -*- coding: utf-8 -*-
"""通用视图辅助函数"""
from django.shortcuts import render

from club.utils.pagination import Pagination


def list_response(request, queryset, table_template, page_template, extra=None, page_size=10):
    """列表页：整页渲染 or 只渲染表格片段（前端 Ajax 局部刷新）"""
    page_object = Pagination(request, queryset, page_size=page_size)
    context = {
        'page_object': page_object,
        'rows': page_object.page_queryset,
        'total_count': page_object.total_count,
        'query_string': request.GET.urlencode(),
    }
    if extra:
        context.update(extra)
    template = table_template if request.GET.get('partial') == '1' else page_template
    return render(request, template, context)


def obj_detail(obj, fields, extra=None):
    """把模型实例转成前端回填用的字典"""
    data = {'id': obj.pk}
    for field in fields:
        value = getattr(obj, field, None)
        if hasattr(value, 'pk') and not isinstance(value, int):
            data[field] = value.pk
        elif hasattr(value, 'hour'):
            data[field] = value.strftime('%Y-%m-%dT%H:%M')
        elif hasattr(value, 'isoformat'):
            data[field] = value.isoformat()
        else:
            data[field] = value
    if extra:
        data.update(extra)
    return data
