# -*- coding: utf-8 -*-
"""权限校验装饰器：'super' 直通，其余按权限码"""

from functools import wraps

from club.utils import jsonresp


def perm_check(code):
    def wrapper(func):
        @wraps(func)
        def inner(request, *args, **kwargs):
            perms = (request.session.get('info') or {}).get('perms') or []
            if 'super' in perms or code in perms:
                return func(request, *args, **kwargs)
            return jsonresp.forbidden()
        return inner
    return wrapper
