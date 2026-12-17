# -*- coding: utf-8 -*-
"""登录 / 注销 / 图片验证码"""

from io import BytesIO

from django import forms
from django.http import HttpResponse
from django.shortcuts import redirect, render

from club import models
from club.utils.code import check_code
from club.utils.encrypt import verify_password


class LoginForm(forms.Form):
    username = forms.CharField(label='用户名', widget=forms.TextInput(
        attrs={'class': 'ipt', 'placeholder': '请输入用户名', 'autocomplete': 'off'}))
    password = forms.CharField(label='密码', widget=forms.PasswordInput(
        attrs={'class': 'ipt', 'placeholder': '请输入密码'}))
    code = forms.CharField(label='验证码', widget=forms.TextInput(
        attrs={'class': 'ipt', 'placeholder': '点击图片可刷新'}))


def login(request):
    if request.method == 'GET':
        return render(request, 'login.html', {'form': LoginForm()})

    form = LoginForm(data=request.POST)
    if form.is_valid():
        input_code = form.cleaned_data['code']
        session_code = request.session.get('image_code', '')
        if not session_code or input_code.upper() != session_code.upper():
            form.add_error('code', '验证码错误或已过期，请点击图片刷新')
            return render(request, 'login.html', {'form': form})

        username = form.cleaned_data['username']
        admin_obj = models.Admin.objects.filter(username=username).first()
        if not admin_obj or not verify_password(form.cleaned_data['password'], admin_obj.password):
            form.add_error('username', '用户名或密码错误')
            return render(request, 'login.html', {'form': form})

        roles = admin_obj.roles.all()
        perms = list(models.Permission.objects.filter(roles__in=roles).distinct()
                     .values_list('code', flat=True))
        if 'super' in list(roles.values_list('code', flat=True)):
            perms.append('super')

        request.session['info'] = {'id': admin_obj.id, 'name': admin_obj.username, 'perms': perms}
        request.session.set_expiry(60 * 60 * 24 * 7)
        return redirect('/dashboard/')

    return render(request, 'login.html', {'form': form})


def logout(request):
    request.session.clear()
    return redirect('/login/')


def image_code(request):
    img, code_string = check_code()
    request.session['image_code'] = code_string
    request.session.set_expiry(60)
    stream = BytesIO()
    img.save(stream, 'png')
    return HttpResponse(stream.getvalue(), content_type='image/png')
