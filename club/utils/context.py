# -*- coding: utf-8 -*-
"""模板上下文：登录信息与权限"""


def nav_context(request):
    info = request.session.get('info') or {}
    perms = info.get('perms') or []
    return {
        'session_info': info,
        'perms': perms,
        'is_super': 'super' in perms,
    }
