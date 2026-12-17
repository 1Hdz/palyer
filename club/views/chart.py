# -*- coding: utf-8 -*-
"""数据统计：独立图表页 + Ajax JSON（数据全部来自数据库聚合）"""

from django.db.models import Avg, Count, Sum
from django.shortcuts import render

from club import models
from club.utils import jsonresp
from club.utils.perms import perm_check


@perm_check('chart:view')
def chart_list(request):
    return render(request, 'club/chart_list.html', {
        'player_total': models.Player.objects.count(),
        'salary_total': models.Salary.objects.aggregate(v=Sum('total'))['v'] or 0,
        'match_total': models.Schedule.objects.count(),
        'commercial_total': models.Commercial.objects.aggregate(v=Sum('amount'))['v'] or 0,
    })


@perm_check('chart:view')
def chart_salary(request):
    """折线图：各月薪资支出"""
    rows = (models.Salary.objects.values('month')
            .annotate(sum_total=Sum('total'), avg_total=Avg('total'))
            .order_by('month'))
    return jsonresp.ok({
        'months': [r['month'] for r in rows],
        'total': [float(r['sum_total'] or 0) for r in rows],
        'avg': [round(float(r['avg_total'] or 0), 1) for r in rows],
    })


@perm_check('chart:view')
def chart_goals(request):
    """柱状图：射手榜 Top 10"""
    rows = (models.Player.objects.filter(goals__gt=0)
            .order_by('-goals', '-assists')[:10])
    return jsonresp.ok({
        'names': [p.name for p in rows],
        'goals': [p.goals for p in rows],
        'assists': [p.assists for p in rows],
    })


@perm_check('chart:view')
def chart_position(request):
    """饼图：各位置人数与身价"""
    rows = (models.Position.objects.annotate(
        count=Count('players'),
        value=Sum('players__market_value'))
        .order_by('sort', 'id'))
    return jsonresp.ok({
        'labels': [r.name for r in rows],
        'counts': [r.count for r in rows],
        'values': [float(r.value or 0) for r in rows],
    })


@perm_check('chart:view')
def chart_result(request):
    """环形图：本赛季胜平负"""
    finished = models.Schedule.objects.filter(status=3)
    win = draw = lose = 0
    for item in finished:
        if item.our_score is None or item.opp_score is None:
            continue
        if item.our_score > item.opp_score:
            win += 1
        elif item.our_score == item.opp_score:
            draw += 1
        else:
            lose += 1
    return jsonresp.ok({
        'labels': ['胜', '平', '负'],
        'values': [win, draw, lose],
        'win_rate': round(win / (win + draw + lose) * 100, 1) if (win + draw + lose) else 0,
    })


@perm_check('chart:view')
def chart_value(request):
    """横向柱状图：身价 Top 8"""
    rows = models.Player.objects.order_by('-market_value')[:8]
    return jsonresp.ok({
        'names': [p.name for p in rows],
        'values': [float(p.market_value) for p in rows],
    })
