# -*- coding: utf-8 -*-
"""
初始化演示数据：python manage.py seed_club [--reset]
数据参考西班牙巴塞罗那足球俱乐部 2026/27 赛季阵容（演示口径，金额单位：万欧）
"""
import os
import random
from datetime import date, datetime, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFont

from club import models
from club.utils.encrypt import hash_password

POSITIONS = [
    ('门将', 'GK', 1, 1, '守门员'),
    ('中后卫', 'CB', 2, 2, '中路防守核心'),
    ('边后卫', 'FB', 2, 3, '边路攻防'),
    ('防守中场', 'DM', 3, 4, '后腰屏障'),
    ('中场', 'CM', 3, 5, '组织中场'),
    ('前腰', 'AM', 3, 6, '进攻组织'),
    ('边锋', 'WG', 4, 7, '边路突破'),
    ('中锋', 'ST', 4, 8, '禁区终结'),
]

PERMISSIONS = [
    ('首页看板', 'dashboard:view', '首页'),
    ('球员列表', 'player:list', '球员中心'),
    ('球员新增', 'player:add', '球员中心'),
    ('球员编辑', 'player:edit', '球员中心'),
    ('球员删除', 'player:delete', '球员中心'),
    ('号码列表', 'jersey:list', '球员中心'),
    ('号码新增', 'jersey:add', '球员中心'),
    ('号码编辑', 'jersey:edit', '球员中心'),
    ('号码删除', 'jersey:delete', '球员中心'),
    ('位置列表', 'position:list', '球员中心'),
    ('位置新增', 'position:add', '球员中心'),
    ('位置编辑', 'position:edit', '球员中心'),
    ('位置删除', 'position:delete', '球员中心'),
    ('赛程列表', 'schedule:list', '竞技管理'),
    ('赛程新增', 'schedule:add', '竞技管理'),
    ('赛程编辑', 'schedule:edit', '竞技管理'),
    ('赛程删除', 'schedule:delete', '竞技管理'),
    ('伤病列表', 'injury:list', '竞技管理'),
    ('伤病新增', 'injury:add', '竞技管理'),
    ('伤病编辑', 'injury:edit', '竞技管理'),
    ('伤病删除', 'injury:delete', '竞技管理'),
    ('薪资列表', 'salary:list', '商务财务'),
    ('薪资新增', 'salary:add', '商务财务'),
    ('薪资编辑', 'salary:edit', '商务财务'),
    ('薪资删除', 'salary:delete', '商务财务'),
    ('公告列表', 'notice:list', '商务财务'),
    ('公告新增', 'notice:add', '商务财务'),
    ('公告编辑', 'notice:edit', '商务财务'),
    ('公告删除', 'notice:delete', '商务财务'),
    ('合作列表', 'commercial:list', '商务财务'),
    ('合作新增', 'commercial:add', '商务财务'),
    ('合作编辑', 'commercial:edit', '商务财务'),
    ('合作删除', 'commercial:delete', '商务财务'),
    ('赛事列表', 'tournament:list', '数据中心'),
    ('赛事新增', 'tournament:add', '数据中心'),
    ('赛事编辑', 'tournament:edit', '数据中心'),
    ('赛事删除', 'tournament:delete', '数据中心'),
    ('数据统计', 'chart:view', '数据中心'),
    ('智能助手', 'ai:chat', '智能助手'),
    ('管理员列表', 'admin:list', '系统设置'),
    ('管理员新增', 'admin:add', '系统设置'),
    ('管理员编辑', 'admin:edit', '系统设置'),
    ('管理员删除', 'admin:delete', '系统设置'),
]

# (号码, 姓名, 英文名, 年龄, 身高, 体重, 国籍, 位置, 惯用脚, 身价, 年薪, 出场, 进球, 助攻, 分钟, 评分, 队长)
PLAYERS = [
    (1, '特尔施特根', 'Marc-André ter Stegen', 34, 187, 80, '德国', '门将', 1, 800, 1500, 10, 0, 0, 900, 7.0, True),
    (13, '佩尼亚', 'Iñaki Peña', 27, 184, 78, '西班牙', '门将', 1, 700, 400, 6, 0, 0, 540, 6.8, False),
    (26, '阿斯特拉拉加', 'Ander Astralaga', 22, 190, 82, '西班牙', '门将', 1, 300, 150, 2, 0, 0, 180, 6.5, False),
    (23, '孔德', 'Jules Koundé', 28, 180, 75, '法国', '边后卫', 1, 5500, 1400, 14, 1, 2, 1230, 7.2, False),
    (3, '巴尔德', 'Alejandro Balde', 23, 175, 70, '西班牙', '边后卫', 2, 5000, 900, 13, 0, 3, 1100, 7.0, False),
    (2, '库巴西', 'Pau Cubarsí', 19, 184, 75, '西班牙', '中后卫', 1, 8000, 500, 15, 1, 1, 1350, 7.4, False),
    (4, '阿劳霍', 'Ronald Araújo', 27, 188, 84, '乌拉圭', '中后卫', 1, 4500, 1300, 9, 0, 0, 780, 7.1, False),
    (15, '克里斯滕森', 'Andreas Christensen', 30, 187, 82, '丹麦', '中后卫', 1, 1200, 1000, 8, 0, 0, 600, 6.9, False),
    (24, '埃里克·加西亚', 'Eric García', 25, 182, 76, '西班牙', '中后卫', 1, 2500, 800, 11, 0, 1, 900, 6.9, False),
    (18, '赫拉德·马丁', 'Gerard Martín', 24, 180, 73, '西班牙', '边后卫', 2, 1200, 350, 7, 0, 1, 520, 6.8, False),
    (31, '埃克托·福特', 'Héctor Fort', 20, 183, 74, '西班牙', '边后卫', 1, 700, 180, 4, 0, 0, 220, 6.5, False),
    (21, '德容', 'Frenkie de Jong', 29, 181, 74, '荷兰', '中场', 1, 3500, 1800, 14, 1, 3, 1150, 7.3, False),
    (8, '佩德里', 'Pedri', 24, 174, 65, '西班牙', '中场', 1, 14000, 1500, 15, 3, 6, 1300, 7.8, False),
    (6, '加维', 'Gavi', 22, 173, 68, '西班牙', '中场', 1, 6000, 900, 6, 0, 1, 350, 6.9, False),
    (20, '奥尔莫', 'Dani Olmo', 28, 179, 72, '西班牙', '前腰', 1, 4500, 1200, 10, 4, 2, 700, 7.2, False),
    (17, '卡萨多', 'Marc Casadó', 23, 174, 66, '西班牙', '防守中场', 1, 3000, 450, 12, 0, 2, 850, 6.9, False),
    (16, '费尔明', 'Fermín López', 23, 178, 70, '西班牙', '前腰', 1, 6000, 700, 14, 4, 3, 950, 7.3, False),
    (30, '马克·贝尔纳尔', 'Marc Bernal', 19, 190, 80, '西班牙', '防守中场', 1, 900, 200, 5, 0, 0, 240, 6.6, False),
    (11, '拉菲尼亚', 'Raphinha', 30, 176, 68, '巴西', '边锋', 2, 8000, 1600, 15, 8, 9, 1280, 7.9, False),
    (10, '亚马尔', 'Lamine Yamal', 19, 180, 72, '西班牙', '边锋', 2, 20000, 1200, 15, 9, 8, 1300, 8.1, False),
    (7, '费兰·托雷斯', 'Ferran Torres', 26, 184, 77, '西班牙', '中锋', 1, 3000, 900, 13, 5, 2, 800, 7.1, False),
    (9, '莱万多夫斯基', 'Robert Lewandowski', 38, 185, 81, '波兰', '中锋', 1, 600, 1600, 12, 7, 1, 720, 7.2, False),
    (14, '拉什福德', 'Marcus Rashford', 29, 185, 80, '英格兰', '边锋', 1, 2800, 1100, 12, 4, 3, 760, 7.0, False),
    (28, '巴尔德吉', 'Roony Bardghji', 22, 180, 70, '瑞典', '边锋', 2, 1500, 300, 8, 2, 1, 400, 6.8, False),
]

TOURNAMENTS = [
    ('西甲', '西班牙足球甲级联赛', 'LALIGA', '2026/27', 1, '第 1 联赛'),
    ('欧冠', '欧洲冠军联赛', 'UEFA', '2026/27', 2, '联赛阶段'),
    ('国王杯', '西班牙国王杯', 'RFEF', '2026/27', 3, '淘汰赛'),
    ('西班牙超级杯', '西班牙超级杯', 'RFEF', '2026/27', 4, '四强赛'),
    ('甘伯杯', '甘伯杯邀请赛', 'FCB', '2026', 5, '季前友谊赛'),
]

SCHEDULES = [
    # (赛事, 轮次, 对手, 主客, 时间, 场地, 状态, 我, 敌)
    ('甘伯杯', '决赛', '曼城', 1, '2026-08-10 20:00', '诺坎普球场', 3, 1, 0),
    ('西甲', '第1轮', '马略卡', 1, '2026-08-16 23:00', '诺坎普球场', 3, 3, 0),
    ('西甲', '第2轮', '莱万特', 2, '2026-08-23 21:00', '巴伦西亚城市球场', 3, 2, 1),
    ('西甲', '第3轮', '巴列卡诺', 1, '2026-08-30 23:30', '诺坎普球场', 3, 1, 1),
    ('西甲', '第4轮', '瓦伦西亚', 2, '2026-09-13 21:00', '梅斯塔利亚球场', 3, 4, 1),
    ('欧冠', '联赛阶段第1轮', '拜仁慕尼黑', 1, '2026-09-20 03:00', '诺坎普球场', 3, 2, 3),
    ('西甲', '第5轮', '皇家社会', 1, '2026-09-27 23:30', '诺坎普球场', 3, 2, 0),
    ('西甲', '第6轮', '塞维利亚', 2, '2026-10-04 21:00', '皮斯胡安球场', 3, 3, 2),
    ('西甲', '第7轮', '赫罗纳', 1, '2026-10-18 23:30', '诺坎普球场', 3, 2, 0),
    ('西甲', '第8轮', '皇家马德里', 2, '2026-10-26 03:00', '伯纳乌球场', 3, 1, 2),
    ('欧冠', '联赛阶段第2轮', '国际米兰', 2, '2026-11-01 03:00', '梅阿查球场', 3, 1, 1),
    ('西甲', '第9轮', '马德里竞技', 1, '2026-11-08 23:30', '诺坎普球场', 3, 3, 1),
    ('西甲', '第10轮', '毕尔巴鄂竞技', 2, '2026-11-22 21:00', '圣马梅斯球场', 3, 2, 2),
    ('西甲', '第11轮', '比利亚雷亚尔', 1, '2026-11-29 23:30', '诺坎普球场', 1, None, None),
    ('西甲', '第12轮', '贝蒂斯', 2, '2026-12-06 21:00', '贝尼托·比利亚马林球场', 1, None, None),
    ('欧冠', '联赛阶段第3轮', '巴黎圣日耳曼', 1, '2026-12-09 03:00', '诺坎普球场', 1, None, None),
    ('西甲', '第13轮', '塞尔塔', 1, '2026-12-13 23:30', '诺坎普球场', 1, None, None),
    ('国王杯', '1/16 决赛', '拉科鲁尼亚', 2, '2026-12-20 21:00', '里亚索球场', 1, None, None),
    ('西甲', '第14轮', '奥萨苏纳', 1, '2026-12-02 23:30', '诺坎普球场', 4, None, None),
]

INJURIES = [
    # (姓名, 伤情, 部位, 受伤, 复出, 严重, 状态)
    ('加维', '右膝内侧半月板撕裂', '膝关节', '2026-09-01', '2027-01-15', 3, 1),
    ('阿劳霍', '左腿股二头肌拉伤', '大腿', '2026-11-10', '2026-12-20', 2, 1),
    ('克里斯滕森', '小腿肌肉疲劳性损伤', '小腿', '2026-10-05', '2026-11-30', 1, 1),
    ('特尔施特根', '腰椎间盘突出复发', '背部', '2026-10-20', '2026-12-10', 2, 1),
    ('费尔明', '右脚踝外侧韧带扭伤', '脚踝', '2026-11-20', '2026-12-05', 1, 1),
    ('佩德里', '内收肌负荷过大', '大腿', '2026-11-15', '2026-11-28', 1, 1),
    ('巴尔德', '左踝关节扭伤', '脚踝', '2026-09-10', '2026-10-01', 1, 2),
]

COMMERCIALS = [
    ('Spotify', 1, 6000, 3, '2026-07-01', '2030-06-30', '安娜·罗梅罗', '亚马尔', '主胸前广告，含诺坎普 LED 权益'),
    ('Nike', 2, 10000, 3, '2026-07-01', '2036-06-30', '马克·韦伯', None, '装备赞助与全球分销'),
    ('卡塔尔航空', 3, 1800, 2, '2026-08-01', '2029-07-31', '哈桑·阿勒萨尼', None, '训练服与客场宣传'),
    ('三星电子', 3, 900, 2, '2026-09-01', '2028-08-31', '金泰勋', None, '球场大屏与训练基地设备'),
    ('可口可乐', 5, 650, 3, '2026-08-15', '2029-12-31', '路易斯·门多萨', None, '西班牙及拉美区域合作'),
    ('阿贾克斯青训', 4, 500, 2, '2026-10-01', '2028-09-30', '扬·德波尔', None, '青训球员交流与教练培训'),
    ('耐克球员代言', 6, 800, 3, '2026-10-15', '2030-10-14', '马克·韦伯', '亚马尔', '个人形象与联名产品'),
    ('FanToken 平台', 5, 1200, 5, '2026-03-01', '2026-06-30', '卡洛斯·迪亚斯', None, '因监管原因提前终止'),
]

NOTICES = [
    ('2026/27 赛季一线队名单公示', '俱乐部已完成新赛季一线队注册，共 24 名球员。球衣号码以「球员号码管理」模块为准，任何号码变更需经球队经理确认。', True),
    ('国家德比远征报名通知', '11 月 26 日客场对阵皇家马德里的远征报名截止到 11 月 20 日 18:00，请各科室在公告下方登记随队人员。', False),
    ('伤病康复训练安排', '康复中球员每日 9:30 在甘伯训练基地 2 号场进行单独恢复训练，体能教练全程跟进。', False),
    ('商务合作合同归档提醒', '本季度新签合同请在签约后 3 个工作日内上传扫描件，并在「球队商务合作」中更新状态为履约中。', False),
    ('冬窗引援预算沟通会', '12 月 5 日 15:00 召开冬窗引援预算沟通会，球探组需提前提交目标位置与预算方案。', False),
]

KNOWLEDGE = [
    ('薪资制度', '薪酬结构', '球员薪酬由基本工资、绩效奖金和扣款三部分构成：基本工资按月固定发放；绩效奖金依据出场次数、进球助攻与球队成绩核定；迟到、违纪或未达标训练会按制度扣款。每月实发金额 = 基本工资 + 奖金 - 扣款，由薪资管理模块自动计算并留档。'),
    ('薪资制度', '伤病期间薪酬', '球员因公受伤（比赛中或俱乐部组织训练中受伤）期间，基本工资照发，绩效奖金按医疗团队出具的伤停证明折算，最长不超过 6 个月；非因公受伤按俱乐部内部规定处理。所有伤病必须在「球员伤病管理」中登记，注明受伤日期与预计复出日期。'),
    ('号码管理', '球衣号码分配规则', '一线队球衣号码范围为 1 至 99，同一号码不得由两名球员同时使用。1 号优先分配给门将；退役号码不得重新分配。号码变更需在「球员号码管理」中登记，并在球员档案中同步。'),
    ('商务合作', '商务合作审批流程', '商务合作分为洽谈中、已签约、履约中、已结算、已终止五个状态。合同金额超过 1000 万欧的项目须经董事会审批；签约后 3 个工作日内完成归档，履约期间每季度复核一次。合作方与合同编号由系统自动生成并只读留痕。'),
    ('赛程管理', '赛程与差旅规定', '主场比赛球队提前 90 分钟到达球场；客场比赛统一乘坐包机或高铁，出发时间为比赛前一日 14:00。赛程在系统中登记后，如需改期必须由赛事主办方书面确认，并在系统中把状态改为已延期。'),
    ('球员管理', '球员档案维护要求', '球员档案需完整填写姓名、年龄、身高、体重、场上位置、身价、年薪与个人数据。身价与年薪每半年复核一次，个人数据在每场比赛后 24 小时内更新。球员头像统一使用正面免冠照，文件不超过 4MB。'),
]


class Command(BaseCommand):
    help = '初始化球队管理系统演示数据（巴萨 2026/27 赛季口径）'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true', help='清空现有业务数据后重建')

    def handle(self, *args, **options):
        if options['reset']:
            self.stdout.write('清空旧的业务数据…')
            models.Commercial.objects.all().delete()
            models.Salary.objects.all().delete()
            models.Injury.objects.all().delete()
            models.Schedule.objects.all().delete()
            models.Notice.objects.all().delete()
            models.Player.objects.all().delete()
            models.JerseyNumber.objects.all().delete()
            models.Tournament.objects.all().delete()
            models.Position.objects.all().delete()
            models.Knowledge.objects.all().delete()

        if models.Player.objects.exists():
            self.stdout.write(self.style.WARNING('已存在球员数据，跳过。如需重建请加 --reset'))
            return

        self._permissions()
        self._roles_and_admins()
        positions = self._positions()
        jerseys = self._jerseys()
        self._players(positions, jerseys)
        self._tournaments()
        self._schedules()
        self._injuries()
        self._salaries()
        self._notices()
        self._commercials()
        self._knowledge()
        self._demo_excel()

        self.stdout.write(self.style.SUCCESS(
            '演示数据完成：球员 %s、赛事 %s、赛程 %s、伤病 %s、薪资 %s、合作 %s' % (
                models.Player.objects.count(), models.Tournament.objects.count(),
                models.Schedule.objects.count(), models.Injury.objects.count(),
                models.Salary.objects.count(), models.Commercial.objects.count())))

    # ------------------------------------------------------------------ 权限
    def _permissions(self):
        for title, code, menu in PERMISSIONS:
            models.Permission.objects.get_or_create(code=code, defaults={'title': title, 'menu': menu})

    def _roles_and_admins(self):
        super_role, _ = models.Role.objects.get_or_create(code='super', defaults={'title': '超级管理员'})
        manager, _ = models.Role.objects.get_or_create(code='manager', defaults={'title': '球队经理'})
        scout, _ = models.Role.objects.get_or_create(code='scout', defaults={'title': '球探'})
        business, _ = models.Role.objects.get_or_create(code='business', defaults={'title': '商务专员'})

        all_codes = [p[1] for p in PERMISSIONS]
        # 超管拥有全部权限，同时登录时还有 'super' 直通标记
        manager_codes = [code for code in all_codes if not code.startswith('admin:')]
        # 球探只读：可看阵容、号码、位置、赛程、伤病、图表和 AI，不改任何业务数据
        scout_codes = [
            'dashboard:view', 'player:list', 'jersey:list', 'position:list',
            'schedule:list', 'injury:list', 'chart:view', 'ai:chat',
        ]
        business_codes = ['dashboard:view', 'commercial:list', 'commercial:add', 'commercial:edit',
                          'salary:list', 'notice:list', 'tournament:list', 'chart:view', 'ai:chat']
        for role, codes in [(super_role, all_codes), (manager, manager_codes),
                            (scout, scout_codes), (business, business_codes)]:
            role.permissions.set(models.Permission.objects.filter(code__in=codes))

        admin_user, created = models.Admin.objects.get_or_create(username='admin')
        if created or not admin_user.password:
            admin_user.password = hash_password('123456')
        admin_user.save()
        admin_user.roles.set([super_role])

        scout_user, created = models.Admin.objects.get_or_create(username='scout')
        if created:
            scout_user.password = hash_password('scout123')
            scout_user.save()
        scout_user.roles.set([scout])

        manager_user, created = models.Admin.objects.get_or_create(username='manager')
        if created:
            manager_user.password = hash_password('manager123')
            manager_user.save()
        manager_user.roles.set([manager])

    # ------------------------------------------------------------------ 基础档案
    def _positions(self):
        result = {}
        for name, code, zone, sort, remark in POSITIONS:
            obj, _ = models.Position.objects.get_or_create(name=name, defaults={
                'code': code, 'zone': zone, 'sort': sort, 'remark': remark})
            result[name] = obj
        return result

    def _jerseys(self):
        result = {}
        used = {p[0] for p in PLAYERS}
        for number in range(1, 41):
            level = 1 if number in used else 2
            if number in (1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 21, 23, 24):
                level = 1
            note = '一线队常用号码' if number in used else '可分配号码'
            obj, _ = models.JerseyNumber.objects.get_or_create(number=number, defaults={'level': level, 'note': note})
            result[number] = obj
        return result

    # ------------------------------------------------------------------ 图片
    def _font(self, size=48):
        for path in ['C:/Windows/Fonts/msyhbd.ttc', 'C:/Windows/Fonts/msyh.ttc',
                     'C:/Windows/Fonts/simhei.ttf', 'C:/Windows/Fonts/arialbd.ttf']:
            if os.path.isfile(path):
                try:
                    return ImageFont.truetype(path, size)
                except Exception:
                    continue
        return ImageFont.load_default()

    def _avatar(self, name, index):
        folder = os.path.join(settings.MEDIA_ROOT, 'avatars')
        os.makedirs(folder, exist_ok=True)
        filename = 'player_%02d.png' % index
        path = os.path.join(folder, filename)
        if not os.path.isfile(path):
            size = 160
            img = Image.new('RGB', (size, size), (13, 42, 77))
            draw = ImageDraw.Draw(img)
            for y in range(size):
                ratio = y / size
                color = (int(0 + 165 * ratio), int(77 + 0 * ratio), int(152 * (1 - ratio) + 68 * ratio))
                draw.line([(0, y), (size, y)], fill=color)
            draw.ellipse([10, 10, size - 10, size - 10], outline=(255, 205, 0), width=4)
            text = name[:2]
            font = self._font(52)
            box = draw.textbbox((0, 0), text, font=font)
            draw.text(((size - (box[2] - box[0])) / 2, (size - (box[3] - box[1])) / 2 - 6),
                      text, font=font, fill=(255, 255, 255))
            img.save(path, 'PNG')
        return 'avatars/%s' % filename

    def _logo(self, text, index):
        folder = os.path.join(settings.MEDIA_ROOT, 'tournament')
        os.makedirs(folder, exist_ok=True)
        filename = 'tournament_%02d.png' % index
        path = os.path.join(folder, filename)
        if not os.path.isfile(path):
            size = 200
            img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            draw.ellipse([6, 6, size - 6, size - 6], fill=(8, 32, 63, 255), outline=(255, 205, 0, 255), width=6)
            draw.ellipse([26, 26, size - 26, size - 26], outline=(165, 0, 68, 255), width=3)
            font = self._font(44)
            box = draw.textbbox((0, 0), text, font=font)
            draw.text(((size - (box[2] - box[0])) / 2, (size - (box[3] - box[1])) / 2 - 8),
                      text, font=font, fill=(255, 255, 255, 255))
            img.save(path, 'PNG')
        return 'tournament/%s' % filename

    def _players(self, positions, jerseys):
        admin = models.Admin.objects.filter(username='admin').first()
        for index, item in enumerate(PLAYERS, start=1):
            (number, name, english, age, height, weight, nationality, position_name, foot,
             value, salary, apps, goals, assists, minutes, rating, captain) = item
            models.Player.objects.create(
                name=name, english_name=english, age=age, height=height, weight=weight,
                nationality=nationality, position=positions[position_name], jersey=jerseys[number],
                foot=foot, market_value=value, salary=salary,
                appearances=apps, goals=goals, assists=assists, minutes=minutes, rating=rating,
                joined_date=date(2026, 7, 1) if index % 3 else date(2025, 7, 1),
                is_captain=captain, avatar=self._avatar(name, index),
                intro='%s，%s，司职%s，2026/27 赛季一线队注册球员。' % (name, nationality, position_name),
            )

    def _tournaments(self):
        for index, (name, full, organizer, season, level, remark) in enumerate(TOURNAMENTS, start=1):
            models.Tournament.objects.create(
                name=name, full_name=full, organizer=organizer, season=season, level=level,
                remark=remark, logo=self._logo(name[:2], index),
            )

    def _schedules(self):
        admin = models.Admin.objects.filter(username='admin').first()
        tournaments = {t.name: t for t in models.Tournament.objects.all()}
        for tournament, round_name, opponent, home_away, match_time, venue, status, our, opp in SCHEDULES:
            models.Schedule.objects.create(
                tournament=tournaments[tournament], round_name=round_name, opponent=opponent,
                home_away=home_away, match_time=timezone.make_aware(datetime.strptime(match_time, '%Y-%m-%d %H:%M')),
                venue=venue, status=status, our_score=our, opp_score=opp,
                created_by=admin, note='' if status == 3 else '赛前 90 分钟到场',
            )

    def _injuries(self):
        players = {p.name: p for p in models.Player.objects.all()}
        for name, injury_type, part, injured, expected, severity, status in INJURIES:
            models.Injury.objects.create(
                player=players[name], injury_type=injury_type, body_part=part,
                injured_date=datetime.strptime(injured, '%Y-%m-%d').date(),
                expected_return=datetime.strptime(expected, '%Y-%m-%d').date(),
                severity=severity, status=status, note='由医疗团队登记，定期复核',
            )

    def _salaries(self):
        random.seed(20261126)
        for player in models.Player.objects.all():
            for month in ['2026-07', '2026-08', '2026-09', '2026-10', '2026-11']:
                base = round(float(player.salary) / 12, 1)
                bonus = round(random.uniform(0, 18), 1) if month in ('2026-09', '2026-10', '2026-11') else 0
                deduction = round(random.uniform(0, 6), 1) if random.random() < 0.35 else 0
                models.Salary.objects.create(
                    player=player, month=month, base=base, bonus=bonus, deduction=deduction,
                    remark='含出场奖金' if bonus else '',
                )

    def _notices(self):
        admin = models.Admin.objects.filter(username='admin').first()
        for title, content, is_top in NOTICES:
            models.Notice.objects.create(title=title, content=content, publisher=admin, is_top=is_top)

    def _commercials(self):
        admin = models.Admin.objects.filter(username='admin').first()
        players = {p.name: p for p in models.Player.objects.all()}
        for index, (partner, category, amount, status, sign, end, contact, player_name, note) in enumerate(COMMERCIALS, start=1):
            models.Commercial.objects.create(
                contract_no='FCB-2026-%04d' % index, partner=partner, category=category,
                amount=amount, status=status,
                sign_date=datetime.strptime(sign, '%Y-%m-%d').date(),
                end_date=datetime.strptime(end, '%Y-%m-%d').date(),
                contact=contact, player=players.get(player_name), owner=admin, note=note,
            )

    def _knowledge(self):
        for category, title, content in KNOWLEDGE:
            models.Knowledge.objects.create(category=category, title=title, content=content)

    def _demo_excel(self):
        """生成一份可导入的 Excel 示例（含一条重复数据，用于演示去重）"""
        from openpyxl import Workbook
        folder = os.path.join(settings.MEDIA_ROOT, 'demo')
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, 'player_import_demo.xlsx')
        wb = Workbook()
        ws = wb.active
        ws.title = '球员导入'
        ws.append(['号码', '姓名', '英文名', '年龄', '身高', '体重', '位置', '国籍', '身价', '年薪', '出场', '进球', '助攻'])
        ws.append([5, '伊尼戈·马丁内斯', 'Iñigo Martínez', 34, 182, 76, '中后卫', '西班牙', 600, 500, 4, 0, 0])
        ws.append([12, '阿尔瑙·特纳斯', 'Arnau Tenas', 25, 185, 78, '门将', '西班牙', 500, 200, 3, 0, 0])
        ws.append([1, '特尔施特根', 'Marc-André ter Stegen', 34, 187, 80, '门将', '德国', 800, 1500, 10, 0, 0])
        wb.save(path)
