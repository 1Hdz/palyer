# -*- coding: utf-8 -*-
"""统一 JSON 响应信封

全站接口约定：
    {"status": true,  "data": ..., "error": null,  "message": "操作成功"}
    {"status": false, "data": null, "error": {...}, "message": "..."}
"""
from decimal import Decimal

from django.http import JsonResponse


def _clean(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, dict):
        return {k: _clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(v) for v in value]
    return value


def ok(data=None, message='操作成功'):
    return JsonResponse({'status': True, 'data': _clean(data), 'error': None, 'message': message})


def fail(error=None, message='操作失败', http_status=200):
    return JsonResponse({'status': False, 'data': None, 'error': _clean(error), 'message': message},
                        status=http_status)


def form_fail(form, message='表单校验未通过'):
    """把 ModelForm 的字段级错误转成 JSON，前端逐字段展示"""
    errors = {}
    for field, msgs in form.errors.items():
        key = field if field != '__all__' else 'non_field'
        errors[key] = [str(m) for m in msgs]
    return fail(errors, message)


def forbidden(message='没有该操作的权限'):
    return JsonResponse({'status': False, 'data': None, 'error': {'perm': [message]},
                         'message': message}, status=403)
