# -*- coding: utf-8 -*-
"""生成演示数据：演示用户 garden / 123456（小园丁），包含 9 个任务、52 条完成记录、
3 条放弃记录、52 棵成熟植物 + 3 棵枯萎植物、3 个目标、8 枚已解锁徽章与 3 个备份。

用法：
    python scripts/seed_demo.py            # 在现有数据库上重建 garden 的演示数据
    python scripts/seed_demo.py --reset    # 先删库重建（仅 MySQL），再写入演示数据
"""
import argparse
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import DB_CONFIG  # noqa: E402
from core.defaults import SPECIES_LIST  # noqa: E402
from core.utils import DT_FMT  # noqa: E402
from services import AppContext  # noqa: E402
from storage import MySQLStorage, create_storage  # noqa: E402

TASKS = [
    # (标题, 描述, 优先级, 状态, 预计番茄)
    ("复习数据库第三章：事务与索引", "梳理事务 ACID、隔离级别与 B+ 树索引", "高", "已完成", 4),
    ("完成 Python 实训报告", "按五章模板撰写实训报告并插入截图", "高", "进行中", 6),
    ("背英语六级单词 100 个", "艾宾浩斯复习表 Day 12", "中", "待办", 2),
    ("蓝桥杯 Java B 组刷题", "动态规划专题 3 题", "中", "待办", 4),
    ("复习高数：复合函数求导", "课后习题 12 道", "中", "已完成", 2),
    ("整理计算机网络笔记", "传输层 TCP 拥塞控制", "低", "已完成", 2),
    ("完成英语六级听力一套", "2025 年 6 月真题", "中", "已完成", 2),
    ("写完实验报告初稿", "数据结构实验四 图的应用", "中", "已完成", 2),
    ("408 真题：操作系统选择题", "2024 年真题 1~20 题", "低", "待办", 2),
]

# 每天完成的番茄： (几天前, 开始时间 HH:MM, 任务下标)
DONE_PLAN = [
    (0, "09:10", 1), (0, "10:00", 1), (0, "14:00", 3), (0, "15:10", 2),
    (1, "07:20", 2), (1, "09:00", 1), (1, "14:00", 3), (1, "20:00", 1),
    (2, "09:00", 0), (2, "10:00", 0), (2, "14:30", 1),
    (3, "08:30", 3), (3, "09:05", 3), (3, "09:40", 3), (3, "10:15", 3),
    (3, "14:00", 0), (3, "14:35", 0), (3, "15:10", 1), (3, "15:45", 1),
    (4, "09:00", 4), (4, "10:00", 4), (4, "14:00", 5), (4, "15:00", 6), (4, "22:35", 7),
    (5, "09:00", 6), (5, "10:00", 7), (5, "14:00", 1), (5, "20:00", 1),
    (6, "09:30", 8), (6, "10:30", 0),
    (8, "09:00", 0), (8, "10:00", 4),
    (9, "09:00", 5), (9, "10:00", 6),
    (11, "09:00", 1), (11, "10:00", 1), (11, "14:00", 3), (11, "15:00", 2),
    (13, "09:00", 0), (13, "10:00", 4),
    (14, "09:00", 5), (14, "10:00", 1),
    (16, "09:00", 6), (16, "10:00", 7), (16, "14:00", 2), (16, "15:00", 4),
    (18, "09:00", 0), (18, "10:00", 5),
    (19, "09:00", 1), (19, "10:00", 2), (19, "14:00", 3),
    (20, "09:00", 0),
]

# 放弃（枯萎）记录： (几天前, 开始时间 HH:MM, 任务下标, 已专注分钟, 备注)
ABANDON_PLAN = [
    (2, "16:00", 3, 8, "被消息打断，中途放弃"),
    (8, "15:00", 3, 12, "临时有事，中途放弃"),
    (13, "16:00", 8, 5, "分心刷手机，主动放弃"),
]


def _dt(ago, hhmm, add_minutes=0):
    day = date.today() - timedelta(days=ago)
    h, m = map(int, hhmm.split(":"))
    return datetime(day.year, day.month, day.day, h, m) + timedelta(minutes=add_minutes)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="先删除 focus_garden 库再重建（MySQL）")
    args = parser.parse_args()

    if args.reset:
        cfg = dict(DB_CONFIG)
        db = cfg.pop("database", "focus_garden")
        try:
            conn = MySQLStorage.__mro__  # noqa: F841  (占位，确保导入正常)
            import pymysql
            raw = pymysql.connect(**cfg, autocommit=True, connect_timeout=3)
            with raw.cursor() as cur:
                cur.execute(f"DROP DATABASE IF EXISTS `{db}`")
            raw.close()
            print(f"已删除数据库 {db}")
        except Exception as exc:
            print(f"跳过删除数据库：{exc}")

    storage, notice = create_storage()
    if notice:
        print("提示：", notice)
    ctx = AppContext(storage, notice)

    # 1) 演示用户
    user = storage.get_user_by_username("garden")
    if user:
        ctx.data.clear_user(user["id"])
        storage.update_user(user["id"], nickname="小园丁")
        user = storage.get_user(user["id"])
    else:
        user = ctx.auth.register("garden", "123456", "小园丁")
    uid = user["id"]

    # 2) 任务
    task_ids = []
    for title, desc, priority, status, est in TASKS:
        t = ctx.tasks.add_task(uid, title, desc, priority, est)
        if status == "已完成":
            ctx.tasks.update_task(uid, t["id"], status="已完成")
        elif status == "进行中":
            ctx.tasks.update_task(uid, t["id"], status="进行中")
        task_ids.append(t["id"])

    # 3) 专注记录 + 植物
    species_idx = 0
    done_count = 0
    for ago, hhmm, t_idx in DONE_PLAN:
        start = _dt(ago, hhmm)
        end = start + timedelta(minutes=25)
        species = SPECIES_LIST[species_idx % len(SPECIES_LIST)]
        species_idx += 1
        ctx.pomodoro.complete_focus(
            uid, task_ids[t_idx], 25, started_at=start.strftime(DT_FMT), ended_at=end.strftime(DT_FMT),
            note=TASKS[t_idx][0], species=species)
        done_count += 1

    for ago, hhmm, t_idx, elapsed, note in ABANDON_PLAN:
        start = _dt(ago, hhmm)
        end = start + timedelta(minutes=elapsed)
        species = SPECIES_LIST[species_idx % len(SPECIES_LIST)]
        species_idx += 1
        ctx.pomodoro.abandon_focus(
            uid, task_ids[t_idx], 25, elapsed_min=elapsed, started_at=start.strftime(DT_FMT),
            ended_at=end.strftime(DT_FMT), note=note, species=species)

    # 休息记录（不生成植物、不计入专注时长）
    for ago, hhmm, minutes, kind in [(0, "10:25", 5, "短休息"), (0, "15:35", 5, "短休息"), (3, "12:00", 15, "长休息")]:
        start = _dt(ago, hhmm)
        end = start + timedelta(minutes=minutes)
        ctx.pomodoro.add_record(uid, None, kind=kind, duration_min=minutes, status="完成",
                                started_at=start.strftime(DT_FMT), ended_at=end.strftime(DT_FMT), note="休息一下")

    # 4) 目标
    ctx.goals.add_goal(uid, "日", 100, "每天至少 4 个番茄")
    ctx.goals.add_goal(uid, "周", 400, "每周约 16 个番茄")
    ctx.goals.add_goal(uid, "月", 1200, "每月 48 个番茄，稳住节奏")

    # 5) 重新检测成就
    unlocked = ctx.achievements.check_and_unlock(uid)

    # 6) 备份
    ctx.backup.create_backup(owner=uid, name="期末复习周备份（12 月）", tag="手动")
    ctx.backup.create_backup(owner=uid, name="十二月专注备份", tag="手动")
    ctx.backup.create_backup(owner=0, name="全库备份 · 演示数据", tag="手动")

    # 7) 汇总输出
    s = ctx.stats.summary(uid)
    print("\n===== 演示数据生成完成 =====")
    print(f"用户：{user['username']} / 123456（{user['nickname']}）")
    print(f"存储：{storage.name}")
    print(f"任务：{len(ctx.tasks.list_tasks(uid))} 个（已完成 {sum(1 for t in ctx.tasks.list_tasks(uid) if t['status'] == '已完成')}）")
    print(f"完成番茄：{done_count} 个，放弃记录：{len(ABANDON_PLAN)} 条")
    print(f"今日：{s['today_minutes']} 分钟 / {s['today_count']} 个；本周：{s['week_minutes']} 分钟；本月：{s['month_minutes']} 分钟")
    print(f"连续天数：{s['streak']} 天（最长 {s['best_streak']} 天）")
    print(f"植物：{s['total_plants']} 棵（成熟 {s['mature_plants']}，枯萎 {s['withered_plants']}）")
    print(f"本次解锁徽章：{[a['name'] for a in unlocked]}")
    print(f"已解锁徽章：{ctx.achievements.user_stats(uid)['unlocked']} / {ctx.achievements.user_stats(uid)['total']}")
    print("全库备份：", len(ctx.backup.list_backups(owner=0)), "个；个人备份：", len(ctx.backup.list_backups(owner=uid)), "个")
    storage.close()


if __name__ == "__main__":
    main()