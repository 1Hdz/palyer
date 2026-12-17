# -*- coding: utf-8 -*-
"""首页数据看板"""

from django.db.models import Avg, Sum
from django.shortcuts import render

from club import models
from club.utils.perms import perm_check


@perm_check('dashboard:view')
def index(request):
    players = models.Player.objects.select_related('position', 'jersey')
    finished = models.Schedule.objects.filter(status=3)
    wins = draws = loses = 0
    for item in finished:
        if item.our_score is None or item.opp_score is None:
            continue
        if item.our_score > item.opp_score:
            wins += 1
        elif item.our_score == item.opp_score:
            draws += 1
        else:
            loses += 1

    context = {
        'player_total': players.count(),
        'squad_value': players.aggregate(v=Sum('market_value'))['v'] or 0,
        'avg_age': round(float(players.aggregate(v=Avg('age'))['v'] or 0), 1),
        'injury_total': models.Injury.objects.filter(status__in=[1, 3]).count(),
        'win_count': wins,
        'draw_count': draws,
        'lose_count': loses,
        'salary_total': models.Salary.objects.aggregate(v=Sum('total'))['v'] or 0,
        'commercial_total': models.Commercial.objects.aggregate(v=Sum('amount'))['v'] or 0,
        'upcoming': models.Schedule.objects.filter(status__in=[1, 2]).order_by('match_time')[:4],
        'recent': finished.order_by('-match_time')[:4],
        'injured': models.Injury.objects.filter(status__in=[1, 3]).select_related('player')[:5],
        'notices': models.Notice.objects.all()[:4],
        'top_players': players.order_by('-market_value')[:5],
        'tournament_total': models.Tournament.objects.count(),
        'position_total': players.values('position').distinct().count(),
        'nationality_total': players.values('nationality').distinct().count(),
        'free_jerseys': models.JerseyNumber.objects.filter(player__isnull=True).count(),
    }
    return render(request, 'dashboard.html', context)
