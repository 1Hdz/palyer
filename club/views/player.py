# -*- coding: utf-8 -*-
"""球员管理：列表 / 搜索 / 分页 / 弹窗 Ajax 增删改 / 头像上传 / Excel 导入导出"""

import io

from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST
from openpyxl import Workbook, load_workbook

from club import models
from club.forms import PlayerForm
from club.utils import jsonresp
from club.utils.perms import perm_check
from club.utils.upload import remove_upload, save_upload
from club.views.base import list_response, obj_detail

FORM_FIELDS = ['name', 'english_name', 'age', 'height', 'weight', 'nationality', 'position',
               'jersey', 'foot', 'market_value', 'salary', 'appearances', 'goals', 'assists',
               'minutes', 'rating', 'joined_date', 'is_captain', 'intro']


def _queryset(request):
    qs = models.Player.objects.select_related('position', 'jersey').all()
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(english_name__icontains=q) | Q(nationality__icontains=q))
    position_id = request.GET.get('position', '').strip()
    if position_id.isdigit():
        qs = qs.filter(position_id=int(position_id))
    foot = request.GET.get('foot', '').strip()
    if foot.isdigit():
        qs = qs.filter(foot=int(foot))
    return qs


@perm_check('player:list')
def player_list(request):
    qs = _queryset(request)
    context = {
        'positions': models.Position.objects.all(),
        'foot_choices': models.Player.FOOT_CHOICES,
        'form': PlayerForm(),
        'modal_title': '新增球员',
        'stat_total': models.Player.objects.count(),
        'stat_value': sum(float(p.market_value or 0) for p in models.Player.objects.all()),
        'stat_injury': models.Injury.objects.filter(status__in=[1, 3]).values('player').distinct().count(),
    }
    return list_response(request, qs, 'club/player_table.html', 'club/player_list.html', context, page_size=10)


def _live_stats():
    """列表页顶部的实时统计（新增 / 编辑 / 删除 / 导入后回传，前端就地更新）"""
    players = models.Player.objects.all()
    return {
        'player_total': players.count(),
        'player_value': round(sum(float(p.market_value or 0) for p in players), 1),
        'player_injury': models.Injury.objects.filter(status__in=[1, 3]).values('player').distinct().count(),
    }


def _save_avatar(request, instance):
    file_obj = request.FILES.get('avatar_file')
    if not file_obj:
        return None
    path, error = save_upload(file_obj, 'avatars')
    if error:
        return error
    if instance.avatar:
        remove_upload(instance.avatar)
    instance.avatar = path
    instance.save(update_fields=['avatar'])
    return None


@perm_check('player:add')
@require_POST
def player_add(request):
    form = PlayerForm(data=request.POST, files=request.FILES)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    player = form.save()
    error = _save_avatar(request, player)
    if error:
        return jsonresp.fail({'avatar_file': [error]}, '头像上传失败')
    return jsonresp.ok(dict({'id': player.pk, 'avatar': player.avatar}, **_live_stats()), '球员「%s」已建档' % player.name)


@perm_check('player:edit')
@require_POST
def player_edit(request, pk):
    player = get_object_or_404(models.Player, pk=pk)
    form = PlayerForm(data=request.POST, files=request.FILES, instance=player)
    if not form.is_valid():
        return jsonresp.form_fail(form)
    form.save()
    error = _save_avatar(request, player)
    if error:
        return jsonresp.fail({'avatar_file': [error]}, '头像上传失败')
    return jsonresp.ok(dict({'id': player.pk, 'avatar': player.avatar}, **_live_stats()), '球员资料已更新')


@perm_check('player:edit')
def player_detail(request, pk):
    player = get_object_or_404(models.Player.objects.select_related('position', 'jersey'), pk=pk)
    data = obj_detail(player, FORM_FIELDS, {
        'jersey_no': player.jersey.number if player.jersey else '',
        'position_name': player.position.name,
        'avatar': player.avatar,
        'avatar_url': '/media/%s' % player.avatar if player.avatar else '',
    })
    return jsonresp.ok(data)


@perm_check('player:delete')
@require_POST
def player_delete(request, pk):
    player = get_object_or_404(models.Player, pk=pk)
    name = player.name
    if player.avatar:
        remove_upload(player.avatar)
    player.delete()
    return jsonresp.ok(_live_stats(), '球员「%s」已删除' % name)


@perm_check('player:add')
@require_POST
def player_import(request):
    """Excel 批量导入：按姓名去重，已存在的跳过"""
    file_obj = request.FILES.get('excel')
    if not file_obj:
        return jsonresp.fail({'excel': ['请选择 Excel 文件']}, '未收到文件')
    if not file_obj.name.lower().endswith('.xlsx'):
        return jsonresp.fail({'excel': ['只支持 .xlsx 格式']}, '文件格式不支持')
    try:
        wb = load_workbook(file_obj, read_only=True, data_only=True)
    except Exception as exc:  # noqa: BLE001
        return jsonresp.fail({'excel': ['Excel 解析失败：%s' % exc]}, 'Excel 解析失败')

    sheet = wb.active
    rows = list(sheet.iter_rows(values_only=True))
    if not rows:
        return jsonresp.fail({'excel': ['表格为空']}, '表格为空')

    header = [str(cell or '').strip() for cell in rows[0]]
    required = ['姓名', '年龄', '身高', '体重', '位置', '身价', '年薪']
    missing = [name for name in required if name not in header]
    if missing:
        return jsonresp.fail({'excel': ['缺少表头：%s' % '、'.join(missing)]}, '表头不符合模板')

    index = {name: header.index(name) for name in header}
    imported, skipped, errors = 0, 0, []
    positions = {p.name: p for p in models.Position.objects.all()}
    existing = set(models.Player.objects.values_list('name', flat=True))

    for line_no, row in enumerate(rows[1:], start=2):
        if row is None or not row or not row[index['姓名']]:
            continue
        name = str(row[index['姓名']]).strip()
        if name in existing:
            skipped += 1
            continue
        try:
            position_name = str(row[index['位置']]).strip()
            position = positions.get(position_name)
            if position is None:
                errors.append('第 %s 行：位置「%s」不存在' % (line_no, position_name))
                continue
            jersey_no = row[index['号码']] if '号码' in index else None
            jersey = None
            if jersey_no:
                jersey = models.JerseyNumber.objects.filter(number=int(jersey_no)).first()
            player = models.Player(
                name=name,
                english_name=str(row[index['英文名']] or '') if '英文名' in index else '',
                age=int(row[index['年龄']]),
                height=int(row[index['身高']]),
                weight=int(row[index['体重']]),
                nationality=str(row[index['国籍']] or '西班牙') if '国籍' in index else '西班牙',
                position=position,
                jersey=jersey,
                market_value=float(row[index['身价']] or 0),
                salary=float(row[index['年薪']] or 0),
                appearances=int(row[index['出场']] or 0) if '出场' in index else 0,
                goals=int(row[index['进球']] or 0) if '进球' in index else 0,
                assists=int(row[index['助攻']] or 0) if '助攻' in index else 0,
            )
            player.full_clean(exclude=['intro', 'avatar', 'created_at'])
            player.save()
            existing.add(name)
            imported += 1
        except Exception as exc:  # noqa: BLE001
            errors.append('第 %s 行：%s' % (line_no, exc))

    message = '导入完成：新增 %s 条，跳过重复 %s 条' % (imported, skipped)
    if errors:
        message += '，%s 行有误' % len(errors)
    return jsonresp.ok(dict({'imported': imported, 'skipped': skipped, 'errors': errors[:20]}, **_live_stats()), message)


@perm_check('player:list')
def player_export(request):
    """把当前搜索结果导出为 Excel"""
    qs = _queryset(request)
    wb = Workbook()
    ws = wb.active
    ws.title = '球员名单'
    headers = ['号码', '姓名', '英文名', '年龄', '身高', '体重', '位置', '国籍', '身价（万欧）',
               '年薪（万欧）', '出场', '进球', '助攻', '评分']
    ws.append(headers)
    for p in qs:
        ws.append([
            p.jersey.number if p.jersey else '',
            p.name, p.english_name, p.age, p.height, p.weight, p.position.name, p.nationality,
            float(p.market_value), float(p.salary), p.appearances, p.goals, p.assists, float(p.rating),
        ])
    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    response = HttpResponse(stream.getvalue(),
                            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = "attachment; filename=player_list.xlsx"
    return response


@perm_check('player:add')
def player_template(request):
    """下载导入模板（含两条示例）"""
    wb = Workbook()
    ws = wb.active
    ws.title = '球员导入模板'
    ws.append(['号码', '姓名', '英文名', '年龄', '身高', '体重', '位置', '国籍', '身价', '年薪', '出场', '进球', '助攻'])
    ws.append([30, '示例球员A', 'Example A', 22, 180, 72, '中场', '西班牙', 3000, 600, 10, 2, 3])
    ws.append([31, '示例球员B', 'Example B', 24, 186, 80, '后卫', '法国', 2500, 500, 8, 0, 1])
    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    response = HttpResponse(stream.getvalue(),
                            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = "attachment; filename=player_import_template.xlsx"
    return response
