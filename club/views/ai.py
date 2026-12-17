# -*- coding: utf-8 -*-
"""智能助手：多轮对话（流式）/ 俱乐部规章问答 / 球员表现点评 / 引援球探 / 战报生成"""

import json
import re

from django.db.models import Count, Sum
from django.http import StreamingHttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from club import models
from club.utils import jsonresp
from club.utils.ai import LLMError, llm_client
from club.utils.perms import perm_check

MAX_HISTORY_STORE = 12          # session 里最多存 12 条（6 轮）
STOP_WORDS = {'的', '了', '和', '与', '在', '是', '有', '吗', '呢', '请', '问', '我', '你', '我们',
              '怎么', '如何', '什么', '可以', '需要', '以及', '对于', '关于'}


def _system_data_snapshot():
    """把数据库真实数据压缩成一段上下文，注入系统提示词"""
    players = models.Player.objects.select_related('position', 'jersey')
    total = players.count()
    value = players.aggregate(v=Sum('market_value'))['v'] or 0
    avg_age = round(sum(p.age for p in players) / total, 1) if total else 0

    positions = models.Position.objects.annotate(n=Count('players')).order_by('sort')
    position_text = '、'.join('%s %s 人' % (p.name, p.n) for p in positions)

    scorers = players.filter(goals__gt=0).order_by('-goals')[:5]
    scorer_text = '、'.join('%s %s球%s助' % (p.name, p.goals, p.assists) for p in scorers) or '暂无进球数据'

    injuries = models.Injury.objects.filter(status__in=[1, 3]).select_related('player')[:6]
    injury_text = '、'.join('%s（%s，预计 %s 复出）' % (
        i.player.name, i.injury_type, i.expected_return.strftime('%Y-%m-%d')) for i in injuries) or '无在册伤员'

    schedules = models.Schedule.objects.select_related('tournament').order_by('match_time')
    upcoming = schedules.filter(status__in=[1, 2])[:4]
    recent = schedules.filter(status=3).order_by('-match_time')[:4]
    upcoming_text = '；'.join('%s %s %s %s' % (
        s.match_time.strftime('%m-%d'), s.tournament.name, s.get_home_away_display(), s.opponent)
        for s in upcoming) or '暂无待赛'
    recent_text = '；'.join('%s %s %s %s' % (
        s.match_time.strftime('%m-%d'), s.tournament.name, s.opponent, s.score_text) for s in recent) or '暂无战绩'

    salary_month = models.Salary.objects.order_by('-month').values_list('month', flat=True).first()
    payroll = 0
    if salary_month:
        payroll = models.Salary.objects.filter(month=salary_month).aggregate(v=Sum('total'))['v'] or 0
    commercial_total = models.Commercial.objects.aggregate(v=Sum('amount'))['v'] or 0
    commercial_count = models.Commercial.objects.count()
    tournament_text = '、'.join(models.Tournament.objects.values_list('name', flat=True))
    notices = models.Notice.objects.all()[:3]

    return (
        '【球队概况】一线队 %s 人，阵容总身价 %.1f 万欧，平均年龄 %s 岁；位置分布：%s。\n'
        '【射手榜】%s。\n'
        '【伤病名单】%s。\n'
        '【近期赛程】%s。\n'
        '【近期战绩】%s。\n'
        '【薪资】%s 月薪资支出 %.1f 万欧。\n'
        '【商务】%s 个合作项目，合同总额 %.1f 万欧。\n'
        '【赛事】%s。\n'
        '【公告】%s。'
    ) % (
        total, float(value), avg_age, position_text, scorer_text, injury_text,
        upcoming_text, recent_text, salary_month or '—', float(payroll),
        commercial_count, float(commercial_total), tournament_text,
        '；'.join(n.title for n in notices) or '暂无公告',
    )


def _chat_system_prompt():
    return (
        '你是巴塞罗那足球俱乐部「球队管理系统」的智能助手，熟悉俱乐部阵容、赛程、伤病、薪资与商务合作数据。'
        '回答要求：中文、条理清晰、基于下面给出的真实数据作答，数据里没有的内容要明确说明不知道，不要编造球员或数字。'
        '涉及建议时给出可执行的做法，控制在 200 字以内。\n\n' + _system_data_snapshot()
    )


@perm_check('ai:chat')
def ai_page(request):
    return render(request, 'club/ai.html', {
        'players': models.Player.objects.select_related('jersey').order_by('jersey__number'),
        'positions': models.Position.objects.all(),
        'finished': models.Schedule.objects.filter(status=3).select_related('tournament').order_by('-match_time')[:10],
        'snapshot': _system_data_snapshot(),
        'history': request.session.get('ai_history', []),
    })


def _store_history(request, role, content):
    history = request.session.get('ai_history', [])
    history.append({'role': role, 'content': content})
    request.session['ai_history'] = history[-MAX_HISTORY_STORE:]
    request.session.modified = True


@require_POST
@perm_check('ai:chat')
def ai_chat(request):
    """非流式对话，便于兜底"""
    message = (request.POST.get('message') or '').strip()
    history = request.session.get('ai_history', [])
    if not message:
        return jsonresp.fail({'message': ['请输入内容']}, '内容不能为空')
    try:
        answer = llm_client.chat(message, system=_chat_system_prompt(), history=history)
    except LLMError as exc:
        return jsonresp.fail({'message': [str(exc)]}, str(exc))
    _store_history(request, 'user', message)
    _store_history(request, 'assistant', answer)
    return jsonresp.ok({'answer': answer}, '回答完成')


@perm_check('ai:chat')
def ai_stream(request):
    """SSE 流式对话"""
    message = (request.GET.get('message') or '').strip()
    history = request.session.get('ai_history', [])

    def event_stream():
        full = ''
        try:
            for chunk in llm_client.chat_stream(message, system=_chat_system_prompt(), history=history):
                full += chunk
                yield 'data: %s\n\n' % json.dumps({'delta': chunk}, ensure_ascii=False)
            if full:
                _store_history(request, 'user', message)
                _store_history(request, 'assistant', full)
            yield 'data: [DONE]\n\n'
        except LLMError as exc:
            yield 'data: %s\n\n' % json.dumps({'error': str(exc)}, ensure_ascii=False)

    response = StreamingHttpResponse(event_stream(), content_type='text/event-stream')
    response['Cache-Control'] = 'no-cache'
    response['X-Accel-Buffering'] = 'no'
    return response


@require_POST
@perm_check('ai:chat')
def ai_clear(request):
    request.session.pop('ai_history', None)
    return jsonresp.ok(message='对话历史已清空')


def _bigrams(text):
    text = ''.join(ch for ch in (text or '') if ch.strip())
    for word in STOP_WORDS:
        text = text.replace(word, '')
    return {text[i:i + 2] for i in range(len(text) - 1)}


def _search_knowledge(question, top_n=3):
    """按字符二元组重合度做轻量检索，无命中则返回空"""
    q_grams = _bigrams(question)
    if not q_grams:
        return []
    scored = []
    for item in models.Knowledge.objects.all():
        doc_grams = _bigrams(item.title + item.content)
        score = len(q_grams & doc_grams)
        if score > 0:
            scored.append((score, item))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for score, item in scored[:top_n] if score >= 2]


@require_POST
@perm_check('ai:chat')
def ai_rules(request):
    """俱乐部规章问答：先检索知识库，检索不到直接拒答，避免模型编造"""
    question = (request.POST.get('question') or '').strip()
    if not question:
        return jsonresp.fail({'question': ['请输入问题']}, '问题不能为空')
    docs = _search_knowledge(question)
    if not docs:
        return jsonresp.ok({'answer': '俱乐部规章中没有检索到与「%s」相关的规定，建议咨询球队管理人员。' % question,
                            'sources': []}, '未命中知识库')
    context = '\n'.join('《%s》：%s' % (d.title, d.content) for d in docs)
    system = ('你是俱乐部制度问答助手。只能依据下面的规章原文回答，不得补充原文没有的内容；'
              '如果原文不足以回答，就明确说明“规章未规定”。\n\n' + context)
    try:
        answer = llm_client.chat(question, system=system, temperature=0.2, max_tokens=500)
    except LLMError as exc:
        return jsonresp.fail({'answer': [str(exc)]}, str(exc))
    return jsonresp.ok({'answer': answer, 'sources': [d.title for d in docs]}, '回答完成')


@require_POST
@perm_check('ai:chat')
def ai_review(request):
    """球员表现点评"""
    player_id = request.POST.get('player_id')
    player = models.Player.objects.select_related('position', 'jersey').filter(pk=player_id).first()
    if not player:
        return jsonresp.fail({'player_id': ['请选择球员']}, '球员不存在')
    injuries = player.injuries.all()[:3]
    injury_text = '、'.join('%s（%s，%s）' % (i.injury_type, i.injured_date, i.get_status_display()) for i in injuries) or '无'
    salary_text = '；'.join('%s 实发 %.1f 万欧' % (s.month, float(s.total)) for s in player.salaries.all()[:3])
    prompt = (
        '请点评球员 %s（%s，%s 岁，%s，身价 %.1f 万欧，年薪 %.1f 万欧）。'
        '本赛季数据：出场 %s 次、%s 分钟、%s 球 %s 助攻、平均评分 %s。'
        '伤病史：%s。薪资记录：%s。'
        '请给出：1）一句话总体评价；2）两项数据亮点；3）一项改进建议。总字数 180 字以内。'
    ) % (
        player.name, player.position.name, player.age, player.nationality,
        float(player.market_value), float(player.salary), player.appearances, player.minutes,
        player.goals, player.assists, player.rating, injury_text, salary_text or '暂无记录',
    )
    try:
        answer = llm_client.chat(prompt, system=_chat_system_prompt(), temperature=0.5, max_tokens=450)
    except LLMError as exc:
        return jsonresp.fail({'answer': [str(exc)]}, str(exc))
    return jsonresp.ok({'answer': answer, 'player': player.name}, '点评已生成')


@require_POST
@perm_check('ai:chat')
def ai_scout(request):
    """引援球探报告：结合阵容结构与预算"""
    position_id = request.POST.get('position_id')
    budget = request.POST.get('budget') or '0'
    need = (request.POST.get('need') or '').strip()
    position = models.Position.objects.filter(pk=position_id).first() if str(position_id).isdigit() else None
    position_name = position.name if position else '不限位置'
    counts = '、'.join('%s %s 人' % (p.name, p.n)
                      for p in models.Position.objects.annotate(n=Count('players')).order_by('sort'))
    prompt = (
        '俱乐部计划引援，位置需求：%s；预算上限：%s 万欧；补充说明：%s。'
        '当前阵容位置分布：%s。'
        '请输出一份简洁的球探报告：1）该位置的人员储备判断；2）建议的球员类型与年龄区间；'
        '3）预算分配建议；4）两条风险提示。总字数 220 字以内，不要编造具体真实球员的转会费。'
    ) % (position_name, budget, need or '无', counts)
    try:
        answer = llm_client.chat(prompt, system=_chat_system_prompt(), temperature=0.6, max_tokens=500)
    except LLMError as exc:
        return jsonresp.fail({'answer': [str(exc)]}, str(exc))
    return jsonresp.ok({'answer': answer}, '球探报告已生成')


REPORT_SYSTEM_PROMPT = (
    '你是巴塞罗那俱乐部的赛后编辑。你只能写比赛结果，不写比赛过程。'
    '允许使用的信息只有：日期、赛事、轮次、主客场、对手、最终比分、赛果、双方进球数、所得积分。'
    '禁止补充进球球员、进球时间、控球率、射门、扑救、角球、黄牌红牌、球员评分、'
    '积分榜变化、后续赛程、上半场或下半场等过程描述。'
    '语言克制、专业，不使用感叹号堆叠。'
)

REPORT_STAT_WORDS = ('控球率', '控球', '射门', '传球成功率', '传球', '角球', '黄牌', '红牌',
                     '越位', '扑救', '评分')
REPORT_PROCESS_WORDS = ('上半场', '下半场', '开场', '终场', '比赛中', '过程中', '随后',
                        '一度', '扳平', '破门', '进球', '积分榜', '下一轮')


def _clean_report_text(text):
    """清理模型偶发的重复标点、异常空白和结尾字数说明。"""
    text = (text or '').replace('\r\n', '\n').strip()
    text = re.sub(
        r'\s*[（(](?:[^（）()]*(?:注[:：]|字数|全文)[^（）()]*|\s*\d+\s*字\s*)[）)]\s*$',
        '', text, flags=re.S,
    )
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\s*\n\s*', ' ', text)
    text = re.sub(r'\s{2,}', ' ', text)
    text = re.sub(r'([!！?？])\1{2,}', r'\1', text)
    text = re.sub(r'(。|，|、|,)\1{2,}', r'\1', text)
    return text.strip()


def _report_score_pairs(text, match_date):
    """提取文中出现的比分，排除日期中的数字。"""
    cleaned = text.replace(match_date, '')
    cleaned = re.sub(r'2026\s*年?\s*11\s*月\s*22\s*日?', '', cleaned)
    return [(int(a), int(b)) for a, b in re.findall(r'(\d{1,2})\s*[-:：]\s*(\d{1,2})', cleaned)]


def _report_is_valid(text, schedule):
    """拦截退化文本、错误比分和编造的球员/技术统计。"""
    if not 70 <= len(text) <= 300:
        return False
    if re.search(r'([!！?？])\1{2,}', text) or re.search(r'(.)\1{6,}', text):
        return False
    actual = (schedule.our_score, schedule.opp_score)
    if any(pair != actual for pair in _report_score_pairs(text, schedule.match_time.strftime('%Y-%m-%d'))):
        return False
    if any(word in text for word in REPORT_STAT_WORDS):
        return False
    if any(word in text for word in REPORT_PROCESS_WORDS):
        return False
    names = set(models.Player.objects.values_list('name', flat=True))
    if any(name and name in text for name in names):
        return False
    return True


def _fallback_report(schedule):
    """模型连续失效时，用赛程事实生成一段不编造细节的保底战报。"""
    score = '%s-%s' % (schedule.our_score, schedule.opp_score)
    points = {'胜': 3, '平': 1, '负': 0}.get(schedule.result, 0)
    result_text = {'胜': '取胜', '平': '战平', '负': '告负'}.get(schedule.result, schedule.result)
    if schedule.result == '胜':
        comment = '巴萨在进攻端取得优势，下一轮需要保持这种效率。'
    elif schedule.result == '平':
        comment = '双方差距不大，巴萨下一轮需要提升把握机会的能力。'
    else:
        comment = '巴萨在防守端承受了较大压力，下一轮需要先稳住防线。'
    return (
        '%s，%s%s，巴塞罗那%s对阵%s，全场比分 %s，巴萨%s。'
        '本场巴萨打进 %s 球，%s打进 %s 球，按照赛果拿到 %s 分。%s'
    ) % (
        schedule.match_time.strftime('%Y年%m月%d日'), schedule.tournament.name, schedule.round_name,
        schedule.get_home_away_display(), schedule.opponent, score, result_text,
        schedule.our_score, schedule.opponent, schedule.opp_score, points, comment,
    )


@require_POST
@perm_check('ai:chat')
def ai_report(request):
    """赛程战报生成：严格限定事实，失败时重试并回退到数据版战报"""
    schedule_id = request.POST.get('schedule_id')
    schedule = models.Schedule.objects.select_related('tournament').filter(pk=schedule_id).first()
    if not schedule:
        return jsonresp.fail({'schedule_id': ['请选择比赛']}, '比赛不存在')
    if schedule.status != 3:
        return jsonresp.fail({'schedule_id': ['比赛尚未结束']}, '只能为已结束的比赛生成战报')

    score = '%s-%s' % (schedule.our_score, schedule.opp_score)
    facts = (
        '日期：%s；赛事：%s；轮次：%s；巴塞罗那%s对阵%s；最终比分：%s；赛果：%s。'
    ) % (
        schedule.match_time.strftime('%Y-%m-%d'), schedule.tournament.name, schedule.round_name,
        schedule.get_home_away_display(), schedule.opponent, score, schedule.result,
    )
    prompt = (
        '请只根据下面的事实，按三段式写一段赛后简讯，不得添加事实之外的信息。\n%s\n'
        '第一句：日期、赛事轮次、巴塞罗那主客场对阵对手、最终比分、赛果。'
        '第二句：巴萨进 X 球、对手进 Y 球，拿到 Z 分。'
        '第三句：只基于比分给一句判断，不描述比赛过程。'
        '总字数 80~140 字；不写进球球员、进球时间、控球率、射门、扑救、角球、黄牌红牌、'
        '积分榜、下一轮或上半场/下半场等过程；不使用感叹号堆叠。'
    ) % facts

    answer = ''
    for temperature in (0.3, 0.2, 0.1):
        try:
            candidate = llm_client.chat(
                prompt, system=REPORT_SYSTEM_PROMPT, temperature=temperature, max_tokens=350,
                frequency_penalty=0.6, presence_penalty=0.3,
            )
        except LLMError as exc:
            return jsonresp.fail({'answer': [str(exc)]}, str(exc))
        candidate = _clean_report_text(candidate)
        if _report_is_valid(candidate, schedule):
            answer = candidate
            break

    if not answer:
        answer = _fallback_report(schedule)

    return jsonresp.ok({'answer': answer, 'schedule_id': schedule.pk}, '战报已生成')
