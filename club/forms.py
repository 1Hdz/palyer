# -*- coding: utf-8 -*-
"""
ModelForm 集合
==============
- 全部新增 / 编辑都在弹窗里完成，后端用 ModelForm 做字段级校验
- 日期字段统一用浏览器日期控件（type=date / datetime-local）
"""
import re

from django import forms

from club import models


class StyledModelForm(forms.ModelForm):
    """统一给控件加样式与占位提示"""

    date_fields = ()
    datetime_fields = ()
    textarea_fields = ('intro', 'content', 'remark')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', 'chk')
                continue
            if name in self.date_fields:
                widget.input_type = 'date'
                widget.attrs.pop('type', None)
                widget.attrs.setdefault('class', 'ipt')
            elif name in self.datetime_fields:
                widget.input_type = 'datetime-local'
                widget.attrs.pop('type', None)
                widget.attrs.setdefault('class', 'ipt')
            elif isinstance(widget, forms.Select):
                widget.attrs.setdefault('class', 'ipt sel')
            elif isinstance(widget, forms.Textarea):
                widget.attrs.setdefault('class', 'ipt txt')
                widget.attrs.setdefault('rows', 3)
            else:
                widget.attrs.setdefault('class', 'ipt')
            if not field.required:
                pass
            if widget.attrs.get('placeholder') is None and not isinstance(widget, (forms.Select, forms.CheckboxInput, forms.FileInput)):
                widget.attrs['placeholder'] = '请输入%s' % field.label


class PlayerForm(StyledModelForm):
    avatar_file = forms.FileField(label='球员头像', required=False,
                                  widget=forms.FileInput(attrs={'accept': 'image/*', 'class': 'ipt file'}))

    class Meta:
        model = models.Player
        fields = ['name', 'english_name', 'age', 'height', 'weight', 'nationality', 'position',
                  'jersey', 'foot', 'market_value', 'salary', 'appearances', 'goals', 'assists',
                  'minutes', 'rating', 'joined_date', 'is_captain', 'intro']
        widgets = {
            'joined_date': forms.DateInput(format='%Y-%m-%d'),
            'intro': forms.Textarea(attrs={'rows': 2}),
        }

    date_fields = ('joined_date',)

    def clean_age(self):
        age = self.cleaned_data.get('age')
        if age is not None and not (15 <= age <= 45):
            raise forms.ValidationError('年龄需在 15 ~ 45 岁之间')
        return age

    def clean_height(self):
        height = self.cleaned_data.get('height')
        if height is not None and not (150 <= height <= 220):
            raise forms.ValidationError('身高需在 150 ~ 220 cm 之间')
        return height

    def clean_weight(self):
        weight = self.cleaned_data.get('weight')
        if weight is not None and not (45 <= weight <= 130):
            raise forms.ValidationError('体重需在 45 ~ 130 kg 之间')
        return weight

    def clean_market_value(self):
        value = self.cleaned_data.get('market_value')
        if value is not None and value < 0:
            raise forms.ValidationError('身价不能为负数')
        return value


class JerseyForm(StyledModelForm):
    class Meta:
        model = models.JerseyNumber
        fields = ['number', 'level', 'note']

    def clean_number(self):
        number = self.cleaned_data.get('number')
        if not (1 <= number <= 99):
            raise forms.ValidationError('球衣号码需在 1 ~ 99 之间')
        return number


class PositionForm(StyledModelForm):
    class Meta:
        model = models.Position
        fields = ['name', 'code', 'zone', 'sort', 'remark']

    def clean_code(self):
        code = (self.cleaned_data.get('code') or '').strip().upper()
        if not re.fullmatch(r'[A-Z]{1,4}', code):
            raise forms.ValidationError('位置代码只能是 1~4 位大写字母，如 GK / CB / ST')
        return code


class ScheduleForm(StyledModelForm):
    class Meta:
        model = models.Schedule
        fields = ['tournament', 'round_name', 'opponent', 'home_away', 'match_time', 'venue',
                  'status', 'our_score', 'opp_score', 'note']
        widgets = {
            'match_time': forms.DateTimeInput(format='%Y-%m-%dT%H:%M'),
        }

    datetime_fields = ('match_time',)

    def clean(self):
        cleaned = super().clean()
        status = cleaned.get('status')
        our_score = cleaned.get('our_score')
        opp_score = cleaned.get('opp_score')
        if status == 3:
            if our_score is None or opp_score is None:
                raise forms.ValidationError('已结束的比赛必须填写双方比分')
        return cleaned


class InjuryForm(StyledModelForm):
    class Meta:
        model = models.Injury
        fields = ['player', 'injury_type', 'body_part', 'injured_date', 'expected_return',
                  'severity', 'status', 'note']
        widgets = {
            'injured_date': forms.DateInput(format='%Y-%m-%d'),
            'expected_return': forms.DateInput(format='%Y-%m-%d'),
        }

    date_fields = ('injured_date', 'expected_return')

    def clean(self):
        cleaned = super().clean()
        injured = cleaned.get('injured_date')
        expected = cleaned.get('expected_return')
        if injured and expected and expected < injured:
            raise forms.ValidationError('预计复出日期不能早于受伤日期')
        return cleaned


class SalaryForm(StyledModelForm):
    class Meta:
        model = models.Salary
        fields = ['player', 'month', 'base', 'bonus', 'deduction', 'remark']
        widgets = {
            'month': forms.TextInput(attrs={'placeholder': '如 2026-11'}),
        }

    def clean_month(self):
        month = (self.cleaned_data.get('month') or '').strip()
        if not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', month):
            raise forms.ValidationError('月份格式应为 YYYY-MM，如 2026-11')
        return month

    def clean(self):
        cleaned = super().clean()
        base = cleaned.get('base') or 0
        bonus = cleaned.get('bonus') or 0
        deduction = cleaned.get('deduction') or 0
        if base < 0 or bonus < 0 or deduction < 0:
            raise forms.ValidationError('金额不能为负数')
        if deduction > base + bonus:
            raise forms.ValidationError('扣款不能超过基本工资与奖金之和')
        return cleaned


class NoticeForm(StyledModelForm):
    class Meta:
        model = models.Notice
        fields = ['title', 'content', 'is_top']

    def clean_content(self):
        content = (self.cleaned_data.get('content') or '').strip()
        if len(content) < 5:
            raise forms.ValidationError('公告内容至少 5 个字')
        return content


class CommercialForm(StyledModelForm):
    class Meta:
        model = models.Commercial
        fields = ['partner', 'category', 'amount', 'status', 'sign_date', 'end_date',
                  'contact', 'player', 'note']
        widgets = {
            'sign_date': forms.DateInput(format='%Y-%m-%d'),
            'end_date': forms.DateInput(format='%Y-%m-%d'),
        }

    date_fields = ('sign_date', 'end_date')

    def clean_amount(self):
        amount = self.cleaned_data.get('amount')
        if amount is not None and amount <= 0:
            raise forms.ValidationError('合同金额必须大于 0')
        return amount

    def clean(self):
        cleaned = super().clean()
        sign_date = cleaned.get('sign_date')
        end_date = cleaned.get('end_date')
        if sign_date and end_date and end_date < sign_date:
            raise forms.ValidationError('到期日期不能早于签约日期')
        return cleaned


class TournamentForm(StyledModelForm):
    class Meta:
        model = models.Tournament
        fields = ['name', 'full_name', 'organizer', 'season', 'level', 'logo', 'remark']
        widgets = {
            'logo': forms.FileInput(attrs={'accept': 'image/*', 'class': 'ipt file'}),
        }


class AdminForm(StyledModelForm):
    password = forms.CharField(label='密码', required=False, widget=forms.PasswordInput(
        attrs={'class': 'ipt', 'placeholder': '新增必填；编辑时留空表示不修改'}))

    class Meta:
        model = models.Admin
        fields = ['username', 'roles']

    def clean_password(self):
        pwd = self.cleaned_data.get('password')
        if pwd:
            if len(pwd) < 6:
                raise forms.ValidationError('密码至少 6 位')
            if not re.search(r'[A-Za-z]', pwd) or not re.search(r'\d', pwd):
                raise forms.ValidationError('密码需同时包含字母与数字')
        return pwd

    def clean(self):
        cleaned = super().clean()
        if not self.instance.pk and not cleaned.get('password'):
            self.add_error('password', '新增管理员必须设置密码')
        return cleaned
