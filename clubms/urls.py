"""球队管理系统路由"""
from django.conf import settings
from django.urls import path, re_path
from django.views.static import serve

from club.views import account, ai, admin as admin_views, chart, commercial, dashboard, injury, jersey, notice, player, position, salary, schedule, tournament

urlpatterns = [
    # 认证
    path('login/', account.login),
    path('logout/', account.logout),
    path('image/code/', account.image_code),

    # 首页看板
    path('', dashboard.index),
    path('dashboard/', dashboard.index),

    # 球员管理
    path('player/list/', player.player_list),
    path('player/add/', player.player_add),
    path('player/import/', player.player_import),
    path('player/export/', player.player_export),
    path('player/template/', player.player_template),
    path('player/<int:pk>/detail/', player.player_detail),
    path('player/<int:pk>/edit/', player.player_edit),
    path('player/<int:pk>/delete/', player.player_delete),

    # 球员号码
    path('jersey/list/', jersey.jersey_list),
    path('jersey/add/', jersey.jersey_add),
    path('jersey/<int:pk>/detail/', jersey.jersey_detail),
    path('jersey/<int:pk>/edit/', jersey.jersey_edit),
    path('jersey/<int:pk>/delete/', jersey.jersey_delete),

    # 场上位置
    path('position/list/', position.position_list),
    path('position/add/', position.position_add),
    path('position/<int:pk>/detail/', position.position_detail),
    path('position/<int:pk>/edit/', position.position_edit),
    path('position/<int:pk>/delete/', position.position_delete),

    # 赛程管理
    path('schedule/list/', schedule.schedule_list),
    path('schedule/add/', schedule.schedule_add),
    path('schedule/<int:pk>/detail/', schedule.schedule_detail),
    path('schedule/<int:pk>/edit/', schedule.schedule_edit),
    path('schedule/<int:pk>/delete/', schedule.schedule_delete),

    # 球员伤病
    path('injury/list/', injury.injury_list),
    path('injury/add/', injury.injury_add),
    path('injury/<int:pk>/detail/', injury.injury_detail),
    path('injury/<int:pk>/edit/', injury.injury_edit),
    path('injury/<int:pk>/delete/', injury.injury_delete),

    # 薪资管理
    path('salary/list/', salary.salary_list),
    path('salary/add/', salary.salary_add),
    path('salary/<int:pk>/detail/', salary.salary_detail),
    path('salary/<int:pk>/edit/', salary.salary_edit),
    path('salary/<int:pk>/delete/', salary.salary_delete),

    # 公告
    path('notice/list/', notice.notice_list),
    path('notice/add/', notice.notice_add),
    path('notice/<int:pk>/detail/', notice.notice_detail),
    path('notice/<int:pk>/edit/', notice.notice_edit),
    path('notice/<int:pk>/delete/', notice.notice_delete),

    # 商务合作
    path('commercial/list/', commercial.commercial_list),
    path('commercial/add/', commercial.commercial_add),
    path('commercial/<int:pk>/detail/', commercial.commercial_detail),
    path('commercial/<int:pk>/edit/', commercial.commercial_edit),
    path('commercial/<int:pk>/delete/', commercial.commercial_delete),

    # 赛事列表
    path('tournament/list/', tournament.tournament_list),
    path('tournament/add/', tournament.tournament_add),
    path('tournament/<int:pk>/detail/', tournament.tournament_detail),
    path('tournament/<int:pk>/edit/', tournament.tournament_edit),
    path('tournament/<int:pk>/delete/', tournament.tournament_delete),

    # 数据统计
    path('chart/list/', chart.chart_list),
    path('chart/salary/', chart.chart_salary),
    path('chart/goals/', chart.chart_goals),
    path('chart/position/', chart.chart_position),
    path('chart/result/', chart.chart_result),
    path('chart/value/', chart.chart_value),

    # 智能助手
    path('ai/', ai.ai_page),
    path('ai/chat/', ai.ai_chat),
    path('ai/stream/', ai.ai_stream),
    path('ai/clear/', ai.ai_clear),
    path('ai/rules/', ai.ai_rules),
    path('ai/review/', ai.ai_review),
    path('ai/scout/', ai.ai_scout),
    path('ai/report/', ai.ai_report),

    # 系统设置
    path('admin/list/', admin_views.admin_list),
    path('admin/add/', admin_views.admin_add),
    path('admin/<int:pk>/detail/', admin_views.admin_detail),
    path('admin/<int:pk>/edit/', admin_views.admin_edit),
    path('admin/<int:pk>/delete/', admin_views.admin_delete),
    path('role/list/', admin_views.role_list),

    # 媒体文件
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}, name='media'),
]
