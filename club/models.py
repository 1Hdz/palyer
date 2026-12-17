# -*- coding: utf-8 -*-
"""
球队管理系统 —— 数据模型
==========================
业务主线：球员档案 → 球衣号码 / 位置 → 赛程 / 伤病 / 薪资 → 商务合作 / 赛事
所有金额统一以“万欧元”为单位；日期字段与前端日期控件配合使用。
"""
from datetime import date

from django.db import models


# ---------------------------------------------------------------- 权限体系
class Permission(models.Model):
    """权限：一个菜单或一类接口对应一条权限码"""

    title = models.CharField(verbose_name='权限名称', max_length=32)
    code = models.CharField(verbose_name='权限标识', max_length=32, unique=True)
    menu = models.CharField(verbose_name='所属菜单', max_length=32, blank=True)

    class Meta:
        db_table = 'club_permission'
        verbose_name = '权限'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.title


class Role(models.Model):
    """角色：超级管理员 / 球队经理 / 球探 / 商务专员"""

    title = models.CharField(verbose_name='角色名称', max_length=32)
    code = models.CharField(verbose_name='角色标识', max_length=32, unique=True)
    permissions = models.ManyToManyField(verbose_name='权限', to='Permission', blank=True, related_name='roles')

    class Meta:
        db_table = 'club_role'
        verbose_name = '角色'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.title


class Admin(models.Model):
    """后台登录账号"""

    username = models.CharField(verbose_name='用户名', max_length=32, unique=True)
    password = models.CharField(verbose_name='密码', max_length=128)
    roles = models.ManyToManyField(verbose_name='角色', to='Role', blank=True, related_name='admins')
    created_at = models.DateTimeField(verbose_name='创建时间', auto_now_add=True)

    class Meta:
        db_table = 'club_admin'
        verbose_name = '管理员'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.username


# ---------------------------------------------------------------- 基础档案
class Position(models.Model):
    """场上位置（基础档案，弹窗 Ajax 增删改查）"""

    ZONE_CHOICES = (
        (1, '门将'),
        (2, '后卫'),
        (3, '中场'),
        (4, '前锋'),
    )

    name = models.CharField(verbose_name='位置名称', max_length=16, unique=True)
    code = models.CharField(verbose_name='位置代码', max_length=8, help_text='如 GK、CB、CM、ST')
    zone = models.SmallIntegerField(verbose_name='位置区域', choices=ZONE_CHOICES, default=3)
    sort = models.SmallIntegerField(verbose_name='排序', default=0)
    remark = models.CharField(verbose_name='说明', max_length=64, blank=True)

    class Meta:
        db_table = 'club_position'
        verbose_name = '场上位置'
        verbose_name_plural = verbose_name
        ordering = ['sort', 'id']

    def __str__(self):
        return self.name


class JerseyNumber(models.Model):
    """球衣号码：号码本身可管理，占用状态由球员关系实时推导"""

    LEVEL_CHOICES = (
        (1, '一线队'),
        (2, '预备队'),
        (3, '退役号码'),
    )

    number = models.SmallIntegerField(verbose_name='球衣号码', unique=True)
    level = models.SmallIntegerField(verbose_name='号码归属', choices=LEVEL_CHOICES, default=1)
    note = models.CharField(verbose_name='备注', max_length=64, blank=True)

    class Meta:
        db_table = 'club_jersey'
        verbose_name = '球衣号码'
        verbose_name_plural = verbose_name
        ordering = ['number']

    def __str__(self):
        return 'No.%s' % self.number

    @property
    def owner(self):
        """占用该号码的球员（没有则返回 None）"""
        return getattr(self, 'player', None)

    @property
    def is_occupied(self):
        return self.owner is not None


class Player(models.Model):
    """球员档案：基本资料 + 身价薪资 + 个人数据"""

    FOOT_CHOICES = (
        (1, '右脚'),
        (2, '左脚'),
        (3, '双脚'),
    )

    name = models.CharField(verbose_name='姓名', max_length=24)
    english_name = models.CharField(verbose_name='英文名', max_length=48, blank=True)
    age = models.SmallIntegerField(verbose_name='年龄')
    height = models.SmallIntegerField(verbose_name='身高（cm）')
    weight = models.SmallIntegerField(verbose_name='体重（kg）')
    nationality = models.CharField(verbose_name='国籍', max_length=24, default='西班牙')
    position = models.ForeignKey(verbose_name='场上位置', to='Position', on_delete=models.PROTECT, related_name='players')
    jersey = models.OneToOneField(
        verbose_name='球衣号码', to='JerseyNumber', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='player'
    )
    foot = models.SmallIntegerField(verbose_name='惯用脚', choices=FOOT_CHOICES, default=1)

    market_value = models.DecimalField(verbose_name='身价（万欧）', max_digits=9, decimal_places=1, default=0)
    salary = models.DecimalField(verbose_name='年薪（万欧）', max_digits=9, decimal_places=1, default=0)

    appearances = models.SmallIntegerField(verbose_name='出场', default=0)
    goals = models.SmallIntegerField(verbose_name='进球', default=0)
    assists = models.SmallIntegerField(verbose_name='助攻', default=0)
    minutes = models.IntegerField(verbose_name='出场分钟', default=0)
    rating = models.DecimalField(verbose_name='平均评分', max_digits=4, decimal_places=2, default=0)

    joined_date = models.DateField(verbose_name='加盟日期', null=True, blank=True)
    is_captain = models.BooleanField(verbose_name='是否队长', default=False)
    avatar = models.CharField(verbose_name='头像路径', max_length=128, blank=True, default='')
    intro = models.TextField(verbose_name='球员简介', blank=True)

    created_at = models.DateTimeField(verbose_name='建档时间', auto_now_add=True)

    class Meta:
        db_table = 'club_player'
        verbose_name = '球员'
        verbose_name_plural = verbose_name
        ordering = ['jersey__number', 'id']

    def __str__(self):
        return self.name

    @property
    def goal_efficiency(self):
        """场均进球，用于列表与统计"""
        if not self.appearances:
            return 0
        return round(self.goals / self.appearances, 2)

    @property
    def age_group(self):
        if self.age <= 21:
            return 'U21'
        if self.age <= 25:
            return 'U25'
        if self.age <= 30:
            return '当打之年'
        return '老将'


# ---------------------------------------------------------------- 赛事与赛程
class Tournament(models.Model):
    """赛事（原“城市列表”）：含 Logo 文件上传"""

    LEVEL_CHOICES = (
        (1, '顶级联赛'),
        (2, '洲际杯赛'),
        (3, '国内杯赛'),
        (4, '超级杯'),
        (5, '友谊赛'),
    )

    name = models.CharField(verbose_name='赛事名称', max_length=32)
    full_name = models.CharField(verbose_name='赛事全称', max_length=64, blank=True)
    organizer = models.CharField(verbose_name='主办方', max_length=32, blank=True)
    season = models.CharField(verbose_name='赛季', max_length=16, default='2026/27')
    level = models.SmallIntegerField(verbose_name='赛事级别', choices=LEVEL_CHOICES, default=1)
    logo = models.ImageField(verbose_name='赛事 Logo', upload_to='tournament/', blank=True, null=True)
    remark = models.CharField(verbose_name='备注', max_length=64, blank=True)

    class Meta:
        db_table = 'club_tournament'
        verbose_name = '赛事'
        verbose_name_plural = verbose_name
        ordering = ['level', 'id']

    def __str__(self):
        return self.name


class Schedule(models.Model):
    """赛程（原“任务管理”）：业务记录，自动关联当前登录账号"""

    HOME_CHOICES = (
        (1, '主场'),
        (2, '客场'),
        (3, '中立场'),
    )
    STATUS_CHOICES = (
        (1, '未开始'),
        (2, '进行中'),
        (3, '已结束'),
        (4, '已延期'),
    )

    tournament = models.ForeignKey(verbose_name='所属赛事', to='Tournament', on_delete=models.PROTECT, related_name='schedules')
    round_name = models.CharField(verbose_name='轮次', max_length=24, default='第1轮')
    opponent = models.CharField(verbose_name='对手', max_length=32)
    home_away = models.SmallIntegerField(verbose_name='主客场', choices=HOME_CHOICES, default=1)
    match_time = models.DateTimeField(verbose_name='开赛时间')
    venue = models.CharField(verbose_name='比赛场地', max_length=48, default='诺坎普球场')
    status = models.SmallIntegerField(verbose_name='状态', choices=STATUS_CHOICES, default=1)
    our_score = models.SmallIntegerField(verbose_name='我方进球', null=True, blank=True)
    opp_score = models.SmallIntegerField(verbose_name='对方进球', null=True, blank=True)
    note = models.CharField(verbose_name='备注', max_length=120, blank=True)
    created_by = models.ForeignKey(verbose_name='创建人', to='Admin', on_delete=models.SET_NULL, null=True, blank=True, related_name='schedules')
    created_at = models.DateTimeField(verbose_name='创建时间', auto_now_add=True)

    class Meta:
        db_table = 'club_schedule'
        verbose_name = '赛程'
        verbose_name_plural = verbose_name
        ordering = ['match_time']

    def __str__(self):
        return '%s vs %s' % (self.tournament.name, self.opponent)

    @property
    def result(self):
        """胜 / 平 / 负 / 未赛"""
        if self.status != 3 or self.our_score is None or self.opp_score is None:
            return '未赛'
        if self.our_score > self.opp_score:
            return '胜'
        if self.our_score == self.opp_score:
            return '平'
        return '负'

    @property
    def result_code(self):
        return {'胜': 1, '平': 2, '负': 3}.get(self.result, 0)

    @property
    def score_text(self):
        if self.our_score is None or self.opp_score is None:
            return '-'
        return '%s : %s' % (self.our_score, self.opp_score)


# ---------------------------------------------------------------- 伤病 / 薪资
class Injury(models.Model):
    """球员伤病（原“考勤管理”）：伤停天数由日期自动推导"""

    SEVERITY_CHOICES = (
        (1, '轻度'),
        (2, '中度'),
        (3, '重度'),
    )
    STATUS_CHOICES = (
        (1, '康复中'),
        (2, '已康复'),
        (3, '赛季报销'),
    )

    player = models.ForeignKey(verbose_name='球员', to='Player', on_delete=models.CASCADE, related_name='injuries')
    injury_type = models.CharField(verbose_name='伤情', max_length=32)
    body_part = models.CharField(verbose_name='部位', max_length=16, blank=True)
    injured_date = models.DateField(verbose_name='受伤日期')
    expected_return = models.DateField(verbose_name='预计复出')
    severity = models.SmallIntegerField(verbose_name='严重程度', choices=SEVERITY_CHOICES, default=1)
    status = models.SmallIntegerField(verbose_name='状态', choices=STATUS_CHOICES, default=1)
    note = models.CharField(verbose_name='备注', max_length=120, blank=True)

    class Meta:
        db_table = 'club_injury'
        verbose_name = '伤病记录'
        verbose_name_plural = verbose_name
        ordering = ['-injured_date']

    def __str__(self):
        return '%s - %s' % (self.player.name, self.injury_type)

    @property
    def days_out(self):
        """预计伤停总天数"""
        if not self.injured_date or not self.expected_return:
            return 0
        return max((self.expected_return - self.injured_date).days, 0)

    @property
    def remaining_days(self):
        """距离复出还剩几天；已康复或过期返回 0"""
        if self.status != 1 or not self.expected_return:
            return 0
        return max((self.expected_return - date.today()).days, 0)

    @property
    def severity_label(self):
        return dict(self.SEVERITY_CHOICES).get(self.severity, '')


class Salary(models.Model):
    """薪资记录：实发 = 基本 + 奖金 - 扣款（保存时自动计算）"""

    player = models.ForeignKey(verbose_name='球员', to='Player', on_delete=models.CASCADE, related_name='salaries')
    month = models.CharField(verbose_name='月份', max_length=7, help_text='如 2026-11')
    base = models.DecimalField(verbose_name='基本工资', max_digits=10, decimal_places=1, default=0)
    bonus = models.DecimalField(verbose_name='奖金', max_digits=10, decimal_places=1, default=0)
    deduction = models.DecimalField(verbose_name='扣款', max_digits=10, decimal_places=1, default=0)
    total = models.DecimalField(verbose_name='实发工资', max_digits=10, decimal_places=1, default=0, editable=False)
    remark = models.CharField(verbose_name='备注', max_length=64, blank=True)

    class Meta:
        db_table = 'club_salary'
        verbose_name = '薪资'
        verbose_name_plural = verbose_name
        ordering = ['-month', 'player__jersey__number']
        unique_together = ('player', 'month')

    def __str__(self):
        return '%s %s' % (self.player.name, self.month)

    def save(self, *args, **kwargs):
        self.total = (self.base or 0) + (self.bonus or 0) - (self.deduction or 0)
        super().save(*args, **kwargs)


class Notice(models.Model):
    """公告（保持不变）"""

    title = models.CharField(verbose_name='标题', max_length=64)
    content = models.TextField(verbose_name='内容')
    publisher = models.ForeignKey(verbose_name='发布人', to='Admin', on_delete=models.SET_NULL, null=True, blank=True, related_name='notices')
    publish_time = models.DateTimeField(verbose_name='发布时间', auto_now_add=True)
    is_top = models.BooleanField(verbose_name='置顶', default=False)

    class Meta:
        db_table = 'club_notice'
        verbose_name = '公告'
        verbose_name_plural = verbose_name
        ordering = ['-is_top', '-publish_time']

    def __str__(self):
        return self.title


class Commercial(models.Model):
    """球队商务合作（原“订单管理”）：业务记录 + 状态 + 登录人"""

    CATEGORY_CHOICES = (
        (1, '胸前广告'),
        (2, '装备赞助'),
        (3, '球场广告'),
        (4, '青训合作'),
        (5, '区域合作'),
        (6, '球员代言'),
    )
    STATUS_CHOICES = (
        (1, '洽谈中'),
        (2, '已签约'),
        (3, '履约中'),
        (4, '已结算'),
        (5, '已终止'),
    )

    contract_no = models.CharField(verbose_name='合同编号', max_length=32, unique=True, blank=True)
    partner = models.CharField(verbose_name='合作方', max_length=48)
    category = models.SmallIntegerField(verbose_name='合作类型', choices=CATEGORY_CHOICES, default=1)
    amount = models.DecimalField(verbose_name='合同金额（万欧）', max_digits=10, decimal_places=1, default=0)
    status = models.SmallIntegerField(verbose_name='状态', choices=STATUS_CHOICES, default=1)
    sign_date = models.DateField(verbose_name='签约日期', null=True, blank=True)
    end_date = models.DateField(verbose_name='到期日期', null=True, blank=True)
    contact = models.CharField(verbose_name='对接人', max_length=24, blank=True)
    player = models.ForeignKey(
        verbose_name='关联球员', to='Player', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='commercials'
    )
    owner = models.ForeignKey(verbose_name='负责人', to='Admin', on_delete=models.SET_NULL, null=True, blank=True, related_name='commercials')
    note = models.CharField(verbose_name='备注', max_length=120, blank=True)
    created_at = models.DateTimeField(verbose_name='创建时间', auto_now_add=True)

    class Meta:
        db_table = 'club_commercial'
        verbose_name = '商务合作'
        verbose_name_plural = verbose_name
        ordering = ['-id']

    def __str__(self):
        return '%s - %s' % (self.partner, self.get_category_display())


class Knowledge(models.Model):
    """俱乐部规章知识库，供智能助手检索"""

    category = models.CharField(verbose_name='分类', max_length=16, blank=True)
    title = models.CharField(verbose_name='标题', max_length=64)
    content = models.TextField(verbose_name='内容')

    class Meta:
        db_table = 'club_knowledge'
        verbose_name = '俱乐部规章'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.title
