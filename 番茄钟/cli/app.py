# -*- coding: utf-8 -*-
"""控制台 CLI：与 GUI 共用同一套 Service 层。

示例：
    python main.py --cli start 25 --task 1
    python main.py --cli stats
    python main.py --cli tasks add "复习数据库" --priority 高 --est 3
    python main.py --cli garden list --stage 已成熟
"""
import argparse
import os
import sys
import time
from datetime import datetime

from config import DEFAULT_FOCUS_MIN
from core.utils import DT_FMT, fmt_minutes, now_str
from core.defaults import SPECIES_LIST
from services import AppContext, ServiceError
from storage import create_storage

BAR_FULL = "█"
BAR_EMPTY = "░"


def _print_header(ctx: AppContext):
    mode = ctx.storage.name
    extra = f"  ⚠ {ctx.notice}" if ctx.notice else ""
    print(f"【专注花园番茄钟】存储：{mode}{extra}")


def _resolve_user(ctx: AppContext, username=None, password=None, create=True):
    username = (username or os.getenv("FG_USER") or "garden").strip()
    password = password or os.getenv("FG_PASSWORD") or "123456"
    user = ctx.storage.get_user_by_username(username)
    if user:
        return ctx.auth.login(username, password)
    if not create:
        raise ServiceError(f"用户 {username} 不存在")
    user = ctx.auth.register(username, password, username)
    print(f"（已自动创建演示用户 {username}，密码 {password}）")
    return user


def _progress_bar(ratio, width=28):
    filled = int(max(0, min(1, ratio)) * width)
    return BAR_FULL * filled + BAR_EMPTY * (width - filled)


def _fmt_clock(seconds):
    seconds = max(0, int(round(seconds)))
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


# ====================================================================== 番茄钟
def cmd_start(ctx, args):
    user = _resolve_user(ctx, args.user, args.password)
    task = None
    if args.task:
        task = ctx.tasks.get_task(user["id"], args.task)
    minutes = args.minutes
    duration_min = max(1, int(round(minutes)))
    total_seconds = args.seconds if args.seconds else minutes * 60
    started_at = datetime.now().strftime(DT_FMT)
    species = args.species if args.species in SPECIES_LIST else SPECIES_LIST[0]
    task_text = task["title"] if task else "自由专注"
    print(f"🍅 开始专注：{duration_min} 分钟 | 任务：{task_text} | 用户：{user['nickname']}（{ctx.storage.name}）")
    print("   按 Ctrl+C 可中途放弃（植物会枯萎）")

    if args.abandon:
        time.sleep(0.5)
        result = ctx.pomodoro.abandon_focus(user["id"], task["id"] if task else None, duration_min,
                                            elapsed_min=duration_min / 2, started_at=started_at,
                                            note="控制台模拟放弃", species=species)
        print(f"\n💧 已放弃专注，{result['plant']['species']}枯萎了（完成度 {result['plant']['progress']}%）")
        return 0

    t0 = time.monotonic()
    try:
        while True:
            elapsed = time.monotonic() - t0
            remain = total_seconds - elapsed
            if remain <= 0:
                break
            bar = _progress_bar(elapsed / total_seconds)
            sys.stdout.write(f"\r   [{bar}] {_fmt_clock(remain)} 剩余")
            sys.stdout.flush()
            time.sleep(min(0.5, max(0.05, remain)))
    except KeyboardInterrupt:
        elapsed = time.monotonic() - t0
        elapsed_min = min(duration_min, elapsed / 60) if not args.seconds else duration_min * (elapsed / total_seconds)
        result = ctx.pomodoro.abandon_focus(user["id"], task["id"] if task else None, duration_min,
                                            elapsed_min=elapsed_min, started_at=started_at,
                                            note="控制台中途放弃", species=species)
        print(f"\n💧 中途放弃，{result['plant']['species']}枯萎了（完成度 {result['plant']['progress']}%）")
        return 0

    sys.stdout.write(f"\r   [{BAR_FULL * 28}] 00:00 \n")
    result = ctx.pomodoro.complete_focus(user["id"], task["id"] if task else None, duration_min,
                                         started_at=started_at, ended_at=now_str(),
                                         note=args.note or "", species=species)
    plant = result["plant"]
    print(f"🌿 专注完成！花园里种下了一棵【{plant['name']}】（{plant['species']}，{plant['stage']}）")
    for ach in result["unlocked"]:
        print(f"🏅 解锁成就：{ach['icon']} {ach['name']} —— {ach['description']}")
    return 0


# ====================================================================== 统计
def cmd_stats(ctx, args):
    user = _resolve_user(ctx, args.user, args.password, create=False)
    s = ctx.stats.summary(user["id"])
    print(f"\n📊 {user['nickname']} 的专注统计（{ctx.storage.name}）")
    print(f"  今日：{fmt_minutes(s['today_minutes'])}（{s['today_count']} 个番茄）")
    print(f"  本周：{fmt_minutes(s['week_minutes'])}（{s['week_count']} 个番茄）")
    print(f"  本月：{fmt_minutes(s['month_minutes'])}（{s['month_count']} 个番茄）")
    print(f"  累计：{fmt_minutes(s['total_minutes'])}（{s['total_count']} 个番茄）")
    print(f"  连续专注：{s['streak']} 天（最长 {s['best_streak']} 天）")
    print(f"  花园植物：{s['total_plants']} 棵（成熟 {s['mature_plants']} / 枯萎 {s['withered_plants']}）")
    print("\n  近 7 天专注时长：")
    for bar in ctx.stats.daily_bars(user["id"], 7):
        blocks = "▇" * min(30, round(bar["minutes"] / 10))
        print(f"    {bar['label']} 周{bar['weekday']}  {bar['minutes']:>4} 分钟  {blocks}")
    print("\n  专注目标：")
    goals = ctx.stats.goal_progress(user["id"])
    if not goals:
        print("    （还没有设置目标，可用 --cli goals add 添加）")
    for g in goals:
        print(f"    [{g['period']}] {g['target_minutes']} 分钟：已完成 {g['current_minutes']} 分钟（{g['percent']}%） {g['note']}")
    return 0


# ====================================================================== 任务
def cmd_tasks(ctx, args):
    user = _resolve_user(ctx, args.user, args.password)
    if args.action == "list":
        rows = ctx.tasks.list_tasks(user["id"], keyword=args.keyword, status=args.status, priority=args.priority)
        print(f"\n📋 待办任务（{len(rows)} 条）")
        for t in rows:
            flag = {"高": "🔴", "中": "🟡", "低": "🟢"}.get(t["priority"], "")
            print(f"  #{t['id']:<3} [{t['status']}] {flag}{t['priority']}  {t['title']}  "
                  f"番茄 {t['pomodoro_done']}/{t['est_pomodoros']}")
        return 0
    if args.action == "add":
        t = ctx.tasks.add_task(user["id"], args.title, args.desc, args.priority, args.est)
        print(f"✅ 已添加任务 #{t['id']}：{t['title']}（{t['priority']}，预计 {t['est_pomodoros']} 个番茄）")
        return 0
    if args.action == "done":
        t = ctx.tasks.toggle_done(user["id"], args.id)
        print(f"✅ 任务 #{t['id']} 状态：{t['status']}")
        _check_achievements(ctx, user["id"])
        return 0
    if args.action == "edit":
        fields = {}
        if args.title:
            fields["title"] = args.title
        if args.desc is not None:
            fields["description"] = args.desc
        if args.priority:
            fields["priority"] = args.priority
        if args.est:
            fields["est_pomodoros"] = args.est
        if args.status:
            fields["status"] = args.status
        t = ctx.tasks.update_task(user["id"], args.id, **fields)
        print(f"✏️ 已更新任务 #{t['id']}：{t['title']} [{t['status']}]")
        return 0
    if args.action == "delete":
        ctx.tasks.delete_task(user["id"], args.id)
        print(f"🗑 已删除任务 #{args.id}")
        return 0
    return 0


def _check_achievements(ctx, user_id):
    for ach in ctx.achievements.check_and_unlock(user_id):
        print(f"🏅 解锁成就：{ach['icon']} {ach['name']} —— {ach['description']}")


# ====================================================================== 花园
def cmd_garden(ctx, args):
    user = _resolve_user(ctx, args.user, args.password)
    if args.action == "list":
        rows = ctx.garden.list_plants(user["id"], keyword=args.keyword, stage=args.stage, species=args.species)
        print(f"\n🌿 专注花园（{len(rows)} 棵植物）")
        for p in rows:
            icon = {"已成熟": "🌳", "生长中": "🌱", "已枯萎": "🥀"}.get(p["stage"], "🌿")
            print(f"  #{p['id']:<3} {icon} {p['name']}  [{p['species']} · {p['stage']} · {p['progress']}%]  "
                  f"种植于 {p['planted_at']}  {p['note']}")
        return 0
    if args.action == "add":
        p = ctx.garden.add_plant(user["id"], name=args.name, species=args.species or "多肉",
                                 stage=args.stage or "已成熟", progress=args.progress, note=args.note or "")
        print(f"🌱 已种下植物 #{p['id']}：{p['name']}（{p['species']} · {p['stage']}）")
        return 0
    if args.action == "edit":
        fields = {}
        if args.name:
            fields["name"] = args.name
        if args.species:
            fields["species"] = args.species
        if args.stage:
            fields["stage"] = args.stage
        if args.progress is not None:
            fields["progress"] = args.progress
        if args.note is not None:
            fields["note"] = args.note
        p = ctx.garden.update_plant(user["id"], args.id, **fields)
        print(f"✏️ 已更新植物 #{p['id']}：{p['name']}（{p['stage']}）")
        return 0
    if args.action == "delete":
        ctx.garden.delete_plant(user["id"], args.id)
        print(f"🗑 已删除植物 #{args.id}")
        return 0
    return 0


# ====================================================================== 记录
def cmd_records(ctx, args):
    user = _resolve_user(ctx, args.user, args.password)
    if args.action == "list":
        rows = ctx.pomodoro.list_records(user["id"], keyword=args.keyword, status=args.status, kind=args.kind)
        print(f"\n🍅 番茄记录（{len(rows)} 条）")
        for r in rows:
            print(f"  #{r['id']:<3} {r['started_at']}  {r['kind']} {r['duration_min']} 分钟  "
                  f"[{r['status']}]  任务：{r.get('task_title') or '自由专注'}  备注：{r.get('note') or ''}")
        return 0
    if args.action == "add":
        res = ctx.pomodoro.add_record(user["id"], task_id=args.task, kind=args.kind, duration_min=args.minutes,
                                      status=args.status, started_at=args.started, note=args.note or "")
        print(f"✅ 已补录记录 #{res['record']['id']}，植物：{res['plant']['name'] if res['plant'] else '无'}")
        for ach in res["unlocked"]:
            print(f"🏅 解锁成就：{ach['icon']} {ach['name']}")
        return 0
    if args.action == "delete":
        ctx.pomodoro.delete_record(user["id"], args.id)
        print(f"🗑 已删除记录 #{args.id}（关联植物一并枯萎移除）")
        return 0
    return 0


# ====================================================================== 目标
def cmd_goals(ctx, args):
    user = _resolve_user(ctx, args.user, args.password)
    if args.action == "list":
        rows = ctx.stats.goal_progress(user["id"])
        if args.period:
            rows = [r for r in rows if r["period"] == args.period]
        print(f"\n🎯 专注目标（{len(rows)} 条）")
        for g in rows:
            print(f"  #{g['id']:<3} [{g['period']}] 目标 {g['target_minutes']} 分钟，"
                  f"已完成 {g['current_minutes']} 分钟（{g['percent']}%） {g['note']}")
        return 0
    if args.action == "add":
        g = ctx.goals.add_goal(user["id"], args.period, args.target, args.note or "")
        print(f"🎯 已添加目标 #{g['id']}：[{g['period']}] {g['target_minutes']} 分钟")
        return 0
    if args.action == "edit":
        fields = {}
        if args.period:
            fields["period"] = args.period
        if args.target:
            fields["target_minutes"] = args.target
        if args.note is not None:
            fields["note"] = args.note
        g = ctx.goals.update_goal(user["id"], args.id, **fields)
        print(f"✏️ 已更新目标 #{g['id']}：[{g['period']}] {g['target_minutes']} 分钟")
        return 0
    if args.action == "delete":
        ctx.goals.delete_goal(user["id"], args.id)
        print(f"🗑 已删除目标 #{args.id}")
        return 0
    return 0


# ====================================================================== 成就
def cmd_achievements(ctx, args):
    if args.action in ("add", "edit", "delete"):
        _resolve_user(ctx, args.user, args.password, create=False)
        if args.action == "add":
            a = ctx.achievements.add_achievement(args.code, args.name, args.desc or "", args.icon or "🏅",
                                                 args.condition, args.threshold)
            print(f"🏅 已添加徽章 #{a['id']}：{a['icon']} {a['name']}")
        elif args.action == "edit":
            fields = {}
            if args.code:
                fields["code"] = args.code
            if args.name:
                fields["name"] = args.name
            if args.desc is not None:
                fields["description"] = args.desc
            if args.icon:
                fields["icon"] = args.icon
            if args.condition:
                fields["condition_type"] = args.condition
            if args.threshold:
                fields["threshold"] = args.threshold
            a = ctx.achievements.update_achievement(args.id, **fields)
            print(f"✏️ 已更新徽章 #{a['id']}：{a['name']}")
        else:
            ctx.achievements.delete_achievement(args.id)
            print(f"🗑 已删除徽章 #{args.id}")
        return 0

    user = _resolve_user(ctx, args.user, args.password)
    if args.action == "check":
        newly = ctx.achievements.check_and_unlock(user["id"])
        if not newly:
            print("🔍 已重新检测，没有新解锁的徽章")
        for a in newly:
            print(f"🏅 解锁成就：{a['icon']} {a['name']} —— {a['description']}")
        return 0
    rows = ctx.achievements.list_for_user(user["id"], keyword=args.keyword, state=args.state)
    stat = ctx.achievements.user_stats(user["id"])
    print(f"\n🏅 成就徽章（已解锁 {stat['unlocked']}/{stat['total']}）")
    for a in rows:
        mark = "✅" if a["unlocked"] else "🔒"
        when = f"  ({a['unlocked_at']})" if a["unlocked"] else ""
        print(f"  {mark} {a['icon']} {a['name']}：{a['description']}{when}")
    return 0


# ====================================================================== 备份 / 导入导出
def cmd_backup(ctx, args):
    user = _resolve_user(ctx, args.user, args.password, create=False)
    owner = 0 if args.full else user["id"]
    if args.action == "list":
        rows = ctx.backup.list_backups(owner=owner, keyword=args.keyword, tag=args.tag)
        print(f"\n💾 备份列表（{len(rows)} 条）")
        for b in rows:
            print(f"  #{b['id']:<3} [{b['tag']}] {b['name']}  {b['size_kb']}KB  {b['created_at']}  {b['summary']}")
        return 0
    if args.action == "create":
        b = ctx.backup.create_backup(owner=owner, name=args.name, tag=args.tag or "手动")
        print(f"💾 已创建备份 #{b['id']}：{b['name']}（{b['size_kb']}KB，{b['summary']}）")
        return 0
    if args.action == "rename":
        b = ctx.backup.rename_backup(args.id, args.new_name)
        print(f"✏️ 备份 #{b['id']} 已重命名为：{b['name']}")
        return 0
    if args.action == "delete":
        ctx.backup.delete_backup(args.id)
        print(f"🗑 已删除备份 #{args.id}")
        return 0
    if args.action == "restore":
        res = ctx.backup.restore_backup(args.id)
        print(f"♻️ 已从备份恢复：{res}")
        return 0
    return 0


def cmd_export(ctx, args):
    user = _resolve_user(ctx, args.user, args.password, create=False)
    if args.full:
        _resolve_user(ctx, args.user, args.password, create=False)
        ctx.data.export_to_file(args.file, user_id=None)
        print(f"📤 已导出全库数据到：{args.file}")
    else:
        ctx.data.export_to_file(args.file, user_id=user["id"])
        print(f"📤 已导出个人数据到：{args.file}")
    return 0


def cmd_import(ctx, args):
    user = _resolve_user(ctx, args.user, args.password)
    if args.full:
        res = ctx.data.import_from_file(args.file, user_id=None, replace=True)
        print(f"📥 全库导入完成：{res}")
    else:
        res = ctx.data.import_from_file(args.file, user_id=user["id"], replace=args.replace)
        print(f"📥 导入完成：{res}")
    return 0


def cmd_clear(ctx, args):
    user = _resolve_user(ctx, args.user, args.password, create=False)
    if args.full:
        ctx.data.clear_all()
        print("🧹 已清空全库业务数据（管理员与默认徽章保留）")
    else:
        ctx.data.clear_user(user["id"])
        print(f"🧹 已清空用户 {user['username']} 的全部任务 / 记录 / 植物 / 目标 / 徽章")
    return 0


def cmd_register(ctx, args):
    u = ctx.auth.register(args.username, args.password, args.nickname or "")
    print(f"✅ 注册成功：{u['username']}（{u['nickname']}），现在可以用 --cli start 开始专注")
    return 0


def cmd_admin(ctx, args):
    admin = ctx.auth.admin_login(args.username, args.password or "admin123")
    if args.action == "summary":
        s = ctx.data.summary()
        print(f"🛠 管理员 {admin['username']} · 全库概览（{s['storage']}）")
        for k in ("users", "tasks", "records", "plants", "achievements", "goals"):
            print(f"  {k}: {s[k]}")
    elif args.action == "users":
        print(f"👥 用户列表（{args.keyword or '全部'}）")
        for u in ctx.auth.list_users(args.keyword):
            print(f"  #{u['id']:<3} {u['username']}（{u['nickname']}） 任务 {u['task_count']} 记录 {u['record_count']} 植物 {u['plant_count']}")
    elif args.action == "delete-user":
        ctx.auth.admin_delete_user(args.id)
        print(f"🗑 已删除用户 #{args.id} 及其全部数据")
    return 0


# ====================================================================== 参数解析
def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("-u", "--user", help="用户名（默认 garden）")
    common.add_argument("-p", "--password", help="密码（默认 123456）")

    parser = argparse.ArgumentParser(prog="focus_garden --cli", description="专注花园番茄钟 控制台")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("start", parents=[common], help="开始一轮番茄钟，例如 --cli start 25 --task 1")
    p.add_argument("minutes", nargs="?", type=float, default=DEFAULT_FOCUS_MIN, help="专注分钟数，默认 25")
    p.add_argument("--task", type=int, help="绑定的任务编号")
    p.add_argument("--note", help="备注")
    p.add_argument("--seconds", type=float, help="用 N 秒模拟整轮计时（演示 / 测试用）")
    p.add_argument("--species", help="指定植物品种")
    p.add_argument("--abandon", action="store_true", help="模拟中途放弃（植物枯萎）")
    p.set_defaults(func=cmd_start)

    p = sub.add_parser("stats", parents=[common], help="查看统计面板")
    p.add_argument("--period", choices=["日", "周", "月"], help="只显示某个周期的目标")
    p.set_defaults(func=cmd_stats)

    p = sub.add_parser("tasks", parents=[common], help="任务管理 list/add/done/edit/delete")
    ts = p.add_subparsers(dest="action", required=True)
    t = ts.add_parser("list"); t.add_argument("--keyword"); t.add_argument("--status"); t.add_argument("--priority")
    t = ts.add_parser("add"); t.add_argument("title"); t.add_argument("--desc", default=""); t.add_argument("--priority", default="中", choices=["高", "中", "低"]); t.add_argument("--est", type=int, default=1)
    t = ts.add_parser("done"); t.add_argument("id", type=int)
    t = ts.add_parser("edit"); t.add_argument("id", type=int); t.add_argument("--title"); t.add_argument("--desc"); t.add_argument("--priority", choices=["高", "中", "低"]); t.add_argument("--est", type=int); t.add_argument("--status", choices=["待办", "进行中", "已完成"])
    t = ts.add_parser("delete"); t.add_argument("id", type=int)
    p.set_defaults(func=cmd_tasks)

    p = sub.add_parser("garden", parents=[common], help="专注花园 list/add/edit/delete")
    gs = p.add_subparsers(dest="action", required=True)
    g = gs.add_parser("list"); g.add_argument("--keyword"); g.add_argument("--stage", choices=["生长中", "已成熟", "已枯萎"]); g.add_argument("--species", choices=SPECIES_LIST)
    g = gs.add_parser("add"); g.add_argument("--name"); g.add_argument("--species", choices=SPECIES_LIST); g.add_argument("--stage", choices=["生长中", "已成熟", "已枯萎"]); g.add_argument("--progress", type=int, default=100); g.add_argument("--note")
    g = gs.add_parser("edit"); g.add_argument("id", type=int); g.add_argument("--name"); g.add_argument("--species", choices=SPECIES_LIST); g.add_argument("--stage", choices=["生长中", "已成熟", "已枯萎"]); g.add_argument("--progress", type=int); g.add_argument("--note")
    g = gs.add_parser("delete"); g.add_argument("id", type=int)
    p.set_defaults(func=cmd_garden)

    p = sub.add_parser("records", parents=[common], help="番茄记录 list/add/delete")
    rs = p.add_subparsers(dest="action", required=True)
    r = rs.add_parser("list"); r.add_argument("--keyword"); r.add_argument("--status", choices=["完成", "放弃"]); r.add_argument("--kind", choices=["专注", "短休息", "长休息"])
    r = rs.add_parser("add"); r.add_argument("--task", type=int); r.add_argument("--kind", default="专注", choices=["专注", "短休息", "长休息"]); r.add_argument("--minutes", type=int, default=25); r.add_argument("--status", default="完成", choices=["完成", "放弃"]); r.add_argument("--started"); r.add_argument("--note")
    r = rs.add_parser("delete"); r.add_argument("id", type=int)
    p.set_defaults(func=cmd_records)

    p = sub.add_parser("goals", parents=[common], help="专注目标 list/add/edit/delete")
    gs2 = p.add_subparsers(dest="action", required=True)
    g = gs2.add_parser("list"); g.add_argument("--period", choices=["日", "周", "月"])
    g = gs2.add_parser("add"); g.add_argument("--period", default="日", choices=["日", "周", "月"]); g.add_argument("--target", type=int, default=120); g.add_argument("--note", default="")
    g = gs2.add_parser("edit"); g.add_argument("id", type=int); g.add_argument("--period", choices=["日", "周", "月"]); g.add_argument("--target", type=int); g.add_argument("--note")
    g = gs2.add_parser("delete"); g.add_argument("id", type=int)
    p.set_defaults(func=cmd_goals)

    p = sub.add_parser("achievements", parents=[common], help="成就徽章 list/check/add/edit/delete")
    a = p.add_subparsers(dest="action", required=True)
    x = a.add_parser("list"); x.add_argument("--keyword"); x.add_argument("--state", choices=["已解锁", "未解锁"])
    a.add_parser("check")
    x = a.add_parser("add"); x.add_argument("--code", required=True); x.add_argument("--name", required=True); x.add_argument("--desc", default=""); x.add_argument("--icon", default="🏅"); x.add_argument("--condition", default="total_focus"); x.add_argument("--threshold", type=int, default=1)
    x = a.add_parser("edit"); x.add_argument("id", type=int); x.add_argument("--code"); x.add_argument("--name"); x.add_argument("--desc"); x.add_argument("--icon"); x.add_argument("--condition"); x.add_argument("--threshold", type=int)
    x = a.add_parser("delete"); x.add_argument("id", type=int)
    p.set_defaults(func=cmd_achievements)

    p = sub.add_parser("backup", parents=[common], help="备份 list/create/rename/delete/restore")
    bs = p.add_subparsers(dest="action", required=True)
    x = bs.add_parser("list"); x.add_argument("--keyword"); x.add_argument("--tag", choices=["手动", "自动"]); x.add_argument("--full", action="store_true")
    x = bs.add_parser("create"); x.add_argument("--name"); x.add_argument("--tag", default="手动", choices=["手动", "自动"]); x.add_argument("--full", action="store_true")
    x = bs.add_parser("rename"); x.add_argument("id", type=int); x.add_argument("new_name")
    x = bs.add_parser("delete"); x.add_argument("id", type=int)
    x = bs.add_parser("restore"); x.add_argument("id", type=int); x.add_argument("--full", action="store_true")
    p.set_defaults(func=cmd_backup)

    p = sub.add_parser("export", parents=[common], help="导出 JSON 文件")
    p.add_argument("file"); p.add_argument("--full", action="store_true")
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("import", parents=[common], help="导入 JSON 文件")
    p.add_argument("file"); p.add_argument("--replace", action="store_true"); p.add_argument("--full", action="store_true")
    p.set_defaults(func=cmd_import)

    p = sub.add_parser("clear", parents=[common], help="清空数据")
    p.add_argument("--full", action="store_true")
    p.set_defaults(func=cmd_clear)

    p = sub.add_parser("register", help="注册新用户：register 用户名 密码 [--nickname 昵称]")
    p.add_argument("username"); p.add_argument("password"); p.add_argument("--nickname")
    p.set_defaults(func=cmd_register)

    p = sub.add_parser("admin", help="管理端命令：admin summary/users/delete-user")
    p.add_argument("action", choices=["summary", "users", "delete-user"])
    p.add_argument("--username", default="admin"); p.add_argument("--password", default="admin123")
    p.add_argument("--keyword"); p.add_argument("--id", type=int)
    p.set_defaults(func=cmd_admin)
    return parser


def run_cli(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    argv = list(sys.argv[1:] if argv is None else argv)
    # 去掉入口处的 --cli
    argv = [a for a in argv if a != "--cli"]
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        storage, notice = create_storage()
    except Exception as exc:
        print(f"❌ 无法初始化存储：{exc}")
        return 1
    ctx = AppContext(storage, notice)
    _print_header(ctx)
    try:
        code = args.func(ctx, args)
    except ServiceError as exc:
        print(f"❌ {exc}")
        return 2
    except Exception as exc:
        print(f"❌ 发生错误：{type(exc).__name__}: {exc}")
        return 1
    finally:
        storage.close()
    return code or 0