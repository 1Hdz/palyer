# -*- coding: utf-8 -*-
"""
自定义分页组件
==============
- 传 QuerySet 自动统计总数，切片只取当前页（SQL LIMIT/OFFSET）
- 页码过多时用省略号折叠，只显示当前页附近窗口
- 翻页、跳转都保留原搜索条件（q / position / status ...）
"""
from django.db.models.query import QuerySet
from django.utils.safestring import mark_safe


class Pagination:
    def __init__(self, request, queryset=None, total_count=0, page_size=10, plus=2, param='page'):
        if isinstance(queryset, QuerySet):
            total_count = queryset.count()
        self.queryset = queryset
        self.total_count = total_count
        self.page_size = page_size
        self.plus = plus
        self.param = param

        page = request.GET.get(param, '1')
        if not str(page).isdigit():
            page = 1
        self.page = int(page)

        total_page = (total_count + page_size - 1) // page_size
        self.total_page_count = total_page if total_page > 0 else 1
        if self.page > self.total_page_count:
            self.page = self.total_page_count
        if self.page < 1:
            self.page = 1

        query_dict = request.GET.copy()
        query_dict._mutable = True
        query_dict.pop(param, None)
        self.query_dict = query_dict

    # ------------------------------------------------------------ 数据切片
    @property
    def start(self):
        return (self.page - 1) * self.page_size

    @property
    def end(self):
        return self.page * self.page_size

    @property
    def page_queryset(self):
        if self.queryset is None:
            raise ValueError('分页组件需要传入 queryset')
        return self.queryset[self.start:self.end]

    @property
    def has_previous(self):
        return self.page > 1

    @property
    def has_next(self):
        return self.page < self.total_page_count

    def _url(self, page):
        q = self.query_dict.copy()
        q._mutable = True
        q[self.param] = page
        return '?%s' % q.urlencode()

    # ------------------------------------------------------------ 页码 HTML
    def html(self):
        parts = []
        parts.append('<a class="pg-btn%s" href="%s">上一页</a>' % (
            ' is-disabled' if not self.has_previous else '', self._url(max(self.page - 1, 1))))

        window_start = max(1, self.page - self.plus)
        window_end = min(self.total_page_count, self.page + self.plus)

        if window_start > 1:
            parts.append('<a class="pg-num" href="%s">1</a>' % self._url(1))
            if window_start > 2:
                parts.append('<span class="pg-ellipsis">…</span>')

        for i in range(window_start, window_end + 1):
            active = ' is-active' if i == self.page else ''
            parts.append('<a class="pg-num%s" href="%s">%s</a>' % (active, self._url(i), i))

        if window_end < self.total_page_count:
            if window_end < self.total_page_count - 1:
                parts.append('<span class="pg-ellipsis">…</span>')
            parts.append('<a class="pg-num" href="%s">%s</a>' % (self._url(self.total_page_count), self.total_page_count))

        parts.append('<a class="pg-btn%s" href="%s">下一页</a>' % (
            ' is-disabled' if not self.has_next else '', self._url(min(self.page + 1, self.total_page_count))))

        # 跳转表单：隐藏字段保留搜索条件
        hidden = []
        for key, values in self.query_dict.lists():
            for value in values:
                hidden.append('<input type="hidden" name="%s" value="%s">' % (key, value))
        jump = (
            '<form class="pg-jump" method="get" action="">'
            + ''.join(hidden) +
            '<input type="number" name="%s" min="1" max="%s" placeholder="%s" class="pg-input">'
            '<button type="submit" class="pg-btn">跳转</button></form>' % (
                self.param, self.total_page_count, self.page)
        )

        meta = '<span class="pg-meta">共 %s 条 / %s 页</span>' % (self.total_count, self.total_page_count)
        return mark_safe('<div class="pager">%s<div class="pg-pages">%s</div>%s</div>' % (
            meta, ''.join(parts), jump))
