# 专注花园番茄钟（Focus Garden）

一个把「番茄工作法」和「养成花园」结合起来的 Windows 桌面应用：每完成一次专注，花园里就长出一棵植物；中途放弃或暂停超过 60 秒，本轮植物就会枯萎。界面用 PyQt6 编写（全部中文、自绘控件），数据以 MySQL 8.0 为主存储，MySQL 不可用时自动降级为本地 JSON 文件或内存存储并在界面上提示。项目同时提供与图形界面共用同一套 Service 层的命令行入口。

> Python 语言程序设计综合实训项目 · 1 人完成

## 功能一览

**用户端（6 个模块，均有列表 / 新增 / 编辑 / 删除 / 搜索筛选）**

| 模块 | 主要功能 |
| --- | --- |
| 番茄钟核心 | 25 / 5 / 15 分钟计时与自定义时长、绑定任务、备注、植物预览、开始 / 暂停 / 继续 / 放弃 / 跳过、暂停超 60 秒判分心、完成庆祝弹窗与成就解锁弹窗、番茄记录列表（补录 / 编辑 / 删除 / 搜索 / 筛选） |
| 专注花园 | 向日葵、仙人掌、多肉、玫瑰、竹子、郁金香 6 个品种的手绘卡片墙，成熟 / 枯萎状态，搜索、按状态和品种筛选、种一棵植物、编辑、删除 |
| 任务绑定 | 待办任务列表、搜索、状态 / 优先级筛选、新增、编辑、完成 / 取消完成、删除，自动统计已用番茄数 |
| 统计面板 | 今日 / 本周 / 本月专注、连续专注天数、近 7 天柱状图、近 16 周热力图；日 / 周 / 月专注目标的搜索、筛选、新增、编辑、删除 |
| 成就系统 | 10 枚默认徽章、解锁进度、搜索、状态筛选、重新检测、解锁弹窗 |
| 数据管理 | 个人备份（搜索 / 类型筛选 / 新建 / 重命名 / 恢复 / 删除）、导出个人 JSON、导出记录 CSV、合并 / 覆盖导入、清空个人数据 |

**管理端（7 个页面）**

系统总览、用户管理、任务管理、番茄记录管理、花园植物管理、成就管理、数据管理。除总览外每个页面都支持列表展示、搜索 / 筛选和新增、编辑、删除；数据管理支持全库备份的新建 / 重命名 / 恢复 / 删除、导出全库 JSON、导入全库（覆盖）、清空全库业务数据。

**命令行 CLI**

`start / stats / tasks / garden / records / goals / achievements / backup / export / import / clear / register / admin` 等子命令，与 GUI 共用 Service 层和存储层。

## 快速开始

环境要求：Windows 10/11、Python 3.10+（开发环境为 Python 3.13）、MySQL 8.0（可选，无 MySQL 会自动降级）。

```powershell
# 1. 安装依赖
cd D:\python\focus_garden
pip install -r requirements.txt

# 2. 启动图形界面
python main.py

# 3. 写入演示数据（会先 DROP 并重建 focus_garden 库，再生成演示用户和数据）
python scripts\seed_demo.py --reset

# 4. 命令行示例
python main.py --cli start 25          # 开始 25 分钟专注
python main.py --cli start --seconds 3 # 3 秒模拟一整轮专注（演示用）
python main.py --cli stats             # 查看统计
python main.py --cli tasks list        # 任务列表
python main.py --cli --help            # 查看全部子命令
```

默认账号：

| 角色 | 账号 | 密码 | 说明 |
| --- | --- | --- | --- |
| 管理员 | `admin` | `admin123` | 首次建库自动创建，可在 `config.py` 的 `DEFAULT_ADMIN` 修改 |
| 演示用户 | `garden` | `123456` | 由 `scripts/seed_demo.py` 生成，昵称「小园丁」 |
| CLI 默认用户 | `garden` | `123456` | 不存在时自动创建；可用 `--user/--password` 或环境变量 `FG_USER/FG_PASSWORD` 指定 |

MySQL 配置集中在 `config.py`，默认 `127.0.0.1:3306`、`root/root`、库名 `focus_garden`，可用环境变量 `FG_DB_HOST / FG_DB_PORT / FG_DB_USER / FG_DB_PASSWORD / FG_DB_NAME` 覆盖。存储模式由 `FG_STORAGE` 控制：`auto`（默认，MySQL → JSON → 内存依次降级）、`mysql`、`json`、`memory`。完整建表 SQL 见 `sql/schema.sql`。

## 项目结构

```
focus_garden/
├─ main.py                 统一入口：无参数启动 GUI，带 --cli 进入命令行
├─ config.py               路径、MySQL 配置、默认时长、徽章等常量
├─ requirements.txt        依赖清单
├─ sql/schema.sql          建库 + 8 张表 + 索引 + 外键 + 默认管理员/徽章
├─ core/                   defaults.py 默认徽章与品种；utils.py 时间 / 哈希 / 格式化
├─ storage/                base.py 抽象接口；mysql_storage.py；json_storage.py（含 MemoryStorage）；__init__.py 存储工厂
├─ services/               auth / task / garden / goal / stats / achievement / pomodoro / data / backup + AppContext
├─ cli/app.py              命令行子命令解析与实现
├─ gui/                    app.py 控制器、theme 主题、widgets 自绘控件、dialogs 对话框、
│  │                       main_window 主页、user_window / admin_window 主窗口、admin_pages 管理页
│  └─ modules/             pomodoro_page、garden_page、tasks_page、stats_page、achievements_page、data_page
├─ scripts/                seed_demo / smoke_gui / capture_screenshots / draw_diagrams / build_report / update_report_toc.ps1
├─ tests/test_services.py  20 个单元测试
├─ data/                   备份与导出文件（JSON 降级时 focus_garden.json 也在这里）
└─ docs/
   ├─ 专注花园番茄钟实训报告.docx / .pdf
   ├─ 报告填写要点清单.md
   └─ images/              31 张报告用图（24 张界面/数据库/CLI 截图 + 7 张自绘图表）
```

## 数据库（8 张表）

`users` 用户、`admins` 管理员、`tasks` 待办任务、`pomodoro_records` 番茄记录、`plants` 花园植物、`achievements` 成就徽章、`user_achievements` 用户成就关联、`goals` 专注目标。字段、类型、可空、外键与索引见 `sql/schema.sql`。

默认 10 枚徽章：初芽 🌱、小园丁 🌿、专注大师 🌳、三日不辍 🔥、七日之约 🏅、番茄收割机 🍅、深度专注 🧘、早起园丁 🌅、夜猫子 🦉、任务终结者 ✅。

## 测试与验证

```powershell
# 单元测试（内存 / JSON / MySQL 三种存储、降级、备份、导入导出、统计、成就、目标）
python -m unittest tests.test_services

# 离屏 GUI 冒烟测试（登录注册、计时、放弃、分心、休息、用户端 6 页、管理端 7 页）
$env:QT_QPA_PLATFORM = "offscreen"; $env:QT_QPA_FONTDIR = "C:\Windows\Fonts"
python scripts\smoke_gui.py
```

## 重新生成截图与实训报告

截图依赖真实 MySQL 中的演示数据，请先运行 `python scripts\seed_demo.py --reset`（会清空并重建 `focus_garden`）。

```powershell
$env:QT_QPA_PLATFORM = "offscreen"; $env:QT_QPA_FONTDIR = "C:\Windows\Fonts"
python scripts\capture_screenshots.py     # 24 张界面 / 数据库 / CLI 截图 → docs/images/fig_*.png
python scripts\draw_diagrams.py           # 7 张自绘图表：数据流图、层次图、E-R 图、4 张流程图

python scripts\build_report.py            # 基于模板封面生成五章报告 docx
.\scripts\update_report_toc.ps1           # 用本机 Word 更新目录域、保存 docx 并导出同名 PDF
```

说明：`build_report.py` 读取 `C:\Users\l1819\AppData\Local\Temp\template_ref.docx`（由 `D:\python\Python语言程序设计综合实训参考模板.doc` 用 Word 另存为 docx 得到）；若该文件被清理，用 Word 打开参考模板另存到同一路径即可。报告代码片段直接从项目源码按行截取，修改源码后请同步检查 `build_report.py` 中的行号。

## 常见问题

- **不想装 MySQL？** 直接用 `python main.py`，程序会提示已降级为 JSON 存储（数据保存在 `data/focus_garden.json`）；也可以用 `$env:FG_STORAGE = "json"` 强制使用 JSON。
- **重置演示数据？** 运行 `python scripts\seed_demo.py --reset`（仅影响本机 `focus_garden` 数据库）。
- **命令行时间太慢？** 用 `--seconds`，例如 `python main.py --cli start --seconds 3 --abandon` 模拟中途放弃。
- **报告封面个人信息？** 封面「专业 / 班级 / 学号 / 姓名」在 Word 中直接手填，详见 `docs/报告填写要点清单.md`。