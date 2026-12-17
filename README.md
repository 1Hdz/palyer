# 球队管理系统（FCB Team Suite）

基于 Django 5 + MySQL 的俱乐部运营管理课程项目。以球队日常管理为业务背景，覆盖球员档案、球衣号码、场上位置、赛程、伤病、薪资、公告、商务合作、赛事数据与智能助手，全部功能围绕真实数据库读写，不含静态假页面。

界面为自研的顶部导航 + 卡片式布局（深蓝 / 石榴红 / 金色），不使用 Bootstrap；jQuery 3.6 与 ECharts 5 已本地化到 `club/static/js`，断网也能正常渲染图表和弹窗。

## 技术栈

| 层次 | 选型 |
| --- | --- |
| 后端 | Python 3.10、Django 5.2.17（纯 Django 模板 + 函数视图，未用 DRF） |
| 数据库 | MySQL 5.7 / 8.0，字符集 `utf8mb4`，驱动 PyMySQL 1.2.3 |
| 前端 | Django 模板、原生 JS + jQuery 3.6、自研 CSS，ECharts 5 本地化 |
| 图像 / 表格 | Pillow（头像与赛事 Logo 生成、上传处理）、openpyxl（Excel 导入导出） |
| 智能助手 | OpenAI 兼容 SDK 对接硅基流动（SiliconFlow），SSE 流式返回 |

## 功能模块

| 模块 | 说明 |
| --- | --- |
| 首页看板 | 球员总数、阵容总身价、平均年龄、伤病人数、胜平负统计、薪资总额、商务总额、即将开赛、近期赛果、身价 Top5、空闲号码数 |
| 球员管理 | 姓名、英文名、年龄、身高、体重、国籍、位置、号码、惯用脚、身价、年薪、出场 / 进球 / 助攻 / 分钟 / 评分、加盟日期、队长、头像、简介；支持 Excel 批量导入与导出；关键词同时匹配姓名 / 英文名 / 国籍，另可按位置、惯用脚筛选，列表服务端分页 |
| 号码管理 | 球衣号码全表唯一，标记号码等级与备注；占用球员由球员档案的一对一关系实时推导，无需手工维护 |
| 位置管理 | 门将 / 后卫 / 中场 / 前锋四大区域内的细分位置，含位置代码、排序与说明 |
| 赛程管理 | 赛事、轮次、对手、主客场、开赛时间、场地、状态、比分；胜平负与比分文案由比分自动推导，新增时记录当前登录账号 |
| 伤病管理 | 伤情、部位、受伤日期、预计复出日期、严重程度、状态；伤停天数与剩余天数自动计算，已康复记录单独标记 |
| 薪资管理 | 基本工资 + 奖金 - 扣款自动算实发；同一球员同一月份只允许一条记录，按月归档 |
| 公告管理 | 标题、正文、置顶；发布人自动关联当前登录账号，置顶公告排在列表最前 |
| 商务合作 | 合作方、类型、金额、状态、签约 / 到期日期、对接人、关联球员；合同号自动生成 `FCB-年份-流水号` |
| 赛事管理 | 赛事名称、全称、主办方、赛季、级别、Logo 上传 |
| 数据统计 | 薪资趋势折线、射手榜柱状、位置分布饼图、胜平负环形、身价横向柱状，全部由后端聚合真实数据 |
| 智能助手 | 多轮对话、俱乐部规章问答、球员表现点评、引援建议、赛程战报，SSE 流式输出 |
| 系统设置 | 管理员账号、角色、权限分配（仅超级管理员可见） |

## 快速开始

### 1. 创建数据库

```sql
CREATE DATABASE fcb_club DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

项目通过 `clubms/__init__.py` 中的 `pymysql.install_as_MySQLdb()` 接管 MySQL 驱动，因此 **不需要** 安装 `mysqlclient`，在 Windows 上也无需 Visual C++ Build Tools。若你本机已具备编译环境、想改用官方驱动，取消 `requirements.txt` 中 `mysqlclient` 那行的注释即可。

### 3. 配置数据库连接

编辑 `clubms/settings.py` 的 `DATABASES`，默认值为：

```python
'NAME': 'fcb_club', 'USER': 'root', 'PASSWORD': '123456',
'HOST': '127.0.0.1', 'PORT': '3306'
```

### 4. 配置智能助手（可选）

把 `.env.example` 复制为 `.env`，填入硅基流动的 Key：

```
SILICONFLOW_API_KEY=sk-xxxxxxxx
SILICONFLOW_MODEL=inclusionAI/Ling-flash-2.0
```

`.env` 由 `clubms/settings.py` 内置的解析逻辑读取，无需安装 `python-dotenv`；该文件已在 `.gitignore` 中排除。不配置 Key 也能启动，只有智能助手会返回「未配置大模型 API Key」提示，其余模块不受影响。

### 5. 迁移并写入演示数据

```bash
python manage.py migrate
python manage.py seed_club --reset
```

`seed_club` 会重建 13 张业务表的演示数据，并用 Pillow 生成球员头像、赛事 Logo，同时输出 Excel 导入示例文件 `media/demo/player_import_demo.xlsx`。重复执行务必带 `--reset`，否则会遇到唯一约束冲突。

### 6. 启动

```bash
python manage.py runserver
```

访问 `http://127.0.0.1:8000/`，未登录会被中间件重定向到 `/login/`。

## 演示账号与权限

| 账号 | 密码 | 角色 | 权限 |
| --- | --- | --- | --- |
| `admin` | `123456` | 超级管理员 | 43 项权限全开，唯一可进入「系统设置」的账号 |
| `manager` | `manager123` | 球队经理 | 39 项，除系统设置外的全部业务权限 |
| `scout` | `scout123` | 球探 | 8 项只读权限：看板、球员、号码、位置、赛程、伤病、图表、助手 |

种子脚本还会创建第 4 个角色「商务专员」（9 项权限：看板、商务合作增改查、薪资查看、公告查看、赛事查看、图表、助手），默认不绑定账号，可在「系统设置」里自行分配。

登录页带图形验证码，点击图片可刷新；密码用 Django `make_password`（PBKDF2-SHA256）哈希存储，不存明文；权限码存在 Session 中，接口越权直接返回 403 JSON。

## 演示数据

| 数据 | 数量 |
| --- | --- |
| 球员 | 24 名（含身价、年薪、赛季数据、队长标记） |
| 球衣号码 | 1~40 号共 40 条 |
| 场上位置 | 8 个 |
| 赛事 | 5 项（西甲、欧冠、国王杯、西班牙超级杯、甘伯杯） |
| 赛程 | 19 场（含已结束、待进行与 1 场延期） |
| 伤病 | 7 条（含 1 条已康复） |
| 薪资 | 5 个月 × 24 人 = 120 条 |
| 商务合作 | 8 条（含 1 条已终止） |
| 公告 | 5 条（1 条置顶） |
| 俱乐部规章 | 6 条（薪资、号码、商务、赛程、档案等制度） |
| 权限 | 43 项，按菜单分组 |

球员名单与赛程按 2026/27 赛季口径做教学化编排，**属于演示占位数据，不是官方真实阵容、身价或薪资**，请勿用于任何真实决策。

## 项目结构

```
player/
├── manage.py
├── requirements.txt
├── .env.example                 # 大模型配置模板（Key 留空）
├── clubms/                      # 项目配置
│   ├── __init__.py              # PyMySQL 接管 MySQLdb
│   ├── settings.py              # 数据库、媒体、.env 解析、大模型配置
│   └── urls.py                  # 74 条路由，含 media/ 静态映射
├── club/
│   ├── models.py                # 13 个模型，显式 db_table='club_xxx'
│   ├── forms.py                 # 10 个 ModelForm（StyledModelForm 统一控件样式）
│   ├── views/                   # 15 个业务模块，按模块拆包
│   │   ├── account.py           # 登录 / 注销 / 验证码
│   │   ├── dashboard.py         # 首页看板
│   │   ├── player.py            # 球员 CRUD、导入、导出
│   │   ├── jersey.py  position.py  schedule.py  injury.py
│   │   ├── salary.py  notice.py  commercial.py  tournament.py
│   │   ├── chart.py             # 5 个图表聚合接口
│   │   ├── ai.py                # 对话与 SSE 流式接口
│   │   ├── admin.py             # 账号、角色、权限
│   │   └── base.py              # 列表渲染辅助：整页渲染与 Ajax 局部表格二选一
│   ├── middleware/auth.py       # 登录拦截（白名单：/login/、/image/code/、/static/、/media/）
│   ├── utils/                   # perms 权限校验、pagination 分页、jsonresp JSON 信封、
│   │                            # code 验证码、encrypt 密码哈希、ai 大模型客户端、context 导航
│   ├── management/commands/seed_club.py   # 演示数据与图片生成
│   ├── templates/               # layout 母版 + 各模块 *_list.html 与 *_table.html 片段
│   └── static/                  # 自研 CSS、弹窗 CRUD JS、jQuery、ECharts
└── media/                       # 头像 avatars/、赛事 Logo tournament/、导入示例 demo/
```

## 数据模型

13 张表，均显式指定 `db_table`，不使用 Django 默认的 `app_label_model` 命名。

| 表名 | 说明 |
| --- | --- |
| `club_permission` | 权限项，含权限码、标题、所属菜单 |
| `club_role` | 角色，与权限多对多 |
| `club_admin` | 管理员账号，与角色多对多（不使用 Django `auth_user`） |
| `club_position` | 场上位置，含区域、排序、说明 |
| `club_jersey` | 球衣号码，号码唯一，含号码等级与备注 |
| `club_player` | 球员档案，一对一关联号码，含技术统计与身价 |
| `club_tournament` | 赛事，含主办方、赛季、级别、Logo |
| `club_schedule` | 赛程，含对手、主客场、比分、状态 |
| `club_injury` | 伤病记录，含部位、严重程度、复出日期 |
| `club_salary` | 月度薪资，`unique_together=('player','month')` |
| `club_notice` | 公告，含置顶标记与发布人 |
| `club_commercial` | 商务合作，合同号自动生成 |
| `club_knowledge` | 俱乐部规章，供智能助手检索回答 |

模型层还封装了若干派生属性，模板里直接使用：球员的 `goal_efficiency`、`age_group`，赛程的 `result`（胜/平/负）、`result_code`、`score_text`，伤病的 `days_out`、`remaining_days`、`severity_label`，薪资的 `total`（基本工资 + 奖金 - 扣款，在 `save()` 中计算）。

## 接口约定

所有写操作都走弹窗 + Ajax，后端统一返回 JSON 信封：

```json
{ "status": true, "data": {}, "error": {}, "message": "保存成功" }
```

- 校验失败：`status=false`，`error` 按字段返回错误信息，前端在对应输入框下标红并弹 Toast
- 权限不足：HTTP 403 + `status=false`，前端提示无权限
- 列表页均为服务端分页，自写分页组件在页码过多时显示首尾页 + `…`，翻页与跳转保留当前搜索条件
- 文件统一落到 `media/`：球员头像 `media/avatars/`，赛事 Logo `media/tournament/`，导入示例 `media/demo/`，数据库只存相对路径

## 智能助手说明

- 入口：顶部「智能助手」，后端 `club/views/ai.py`，前端用 `EventSource` 消费 SSE
- 数据来源：把球员、赛程、伤病、薪资、商务等真实库内数据作为上下文注入系统提示词，回答基于当前数据库，不是固定文案
- 依赖：`openai` SDK（OpenAI 兼容协议），改为惰性导入——未安装时仅助手报「未安装 openai 依赖」，不影响整站启动
- 未配置 Key 或网络不通时返回明确的错误提示，不会白屏

## 常见问题

**连不上 MySQL**
确认 MySQL 服务已启动、`fcb_club` 库已创建、账号密码与 `settings.py` 一致。若报 `Unknown database 'fcb_club'`，说明只建了服务没建库；若报认证插件错误，执行：

```sql
ALTER USER 'root'@'localhost' IDENTIFIED WITH mysql_native_password BY '123456';
```

**`No module named 'MySQLdb'`**
`clubms/__init__.py` 里的 PyMySQL 适配没生效，检查文件是否存在、`PyMySQL` 是否安装。

**Excel 导入全部被跳过**
导入按「姓名」判重，表头必须包含姓名、年龄、身高、体重、位置、身价、年薪等列。示例文件 `media/demo/player_import_demo.xlsx` 里故意放了一条已存在的「特尔施特根」，用于演示跳过逻辑。

**图表空白**
确认 `club/static/js/echarts.min.js` 已加载；图表接口需要登录态，未登录会返回 403。

**智能助手提示未配置 Key**
在项目根目录创建 `.env` 并填写 `SILICONFLOW_API_KEY`，重启服务。

**改了数据库密码后启动报错**
同步修改 `clubms/settings.py` 的 `DATABASES['default']`，本项目的数据库配置不读 `.env`。

## 说明

本项目为《软件开发框架》课程实践作品，用于教学演示：包含完整的 CRUD、权限控制、文件上传、Excel 导入导出、数据可视化与大模型对话链路，代码结构按「配置 / 模型 / 表单 / 视图包 / 工具 / 模板 / 静态资源」分层，便于继续扩展模块。
