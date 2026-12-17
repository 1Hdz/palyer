# -*- coding: utf-8 -*-
"""登录认证中间件：未登录一律跳转登录页（登录页、验证码、静态/媒体资源放行）"""
from django.shortcuts import redirect


class ClubAuthMiddleware:
    WHITE_LIST = ['/login/', '/image/code/', '/static/']

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info
        if path in self.WHITE_LIST or path.startswith('/static/') or path.startswith('/media/'):
            return self.get_response(request)

        if not request.session.get('info'):
            return redirect('/login/')

        return self.get_response(request)
