# -*- coding: utf-8 -*-
"""统计服务：日 / 周 / 月专注时长、连续天数、近 7 天柱状数据、热力图数据、目标完成度。"""
from collections import defaultdict
from datetime import date, timedelta

from core.utils import DATE_FMT, date_range_days, month_range, week_range


class StatsService:
    def __init__(self, storage):
        self.storage = storage

    # ------------------------------------------------------------ 基础数据
    def focus_records(self, user_id):
        """只统计“专注”类型且状态为“完成”的记录，休息与放弃不计入专注时长。"""
        return self.storage.list_records(user_id=user_id, kind="专注", status="完成")

    def daily_map(self, user_id):
        """返回 {日期字符串: {'minutes': x, 'count': n}}。"""
        result = defaultdict(lambda: {"minutes": 0, "count": 0})
        for r in self.focus_records(user_id):
            day = (r.get("started_at") or "")[:10]
            if not day:
                continue
            result[day]["minutes"] += int(r.get("duration_min") or 0)
            result[day]["count"] += 1
        return dict(result)

    @staticmethod
    def calc_streak(dates, today=None):
        """连续专注天数：从今天（今天没有则从昨天）开始往前数连续有记录的天数。"""
        today = today or date.today()
        dates = set(dates)
        if today.strftime(DATE_FMT) in dates:
            cur = today
        else:
            cur = today - timedelta(days=1)
        streak = 0
        while cur.strftime(DATE_FMT) in dates:
            streak += 1
            cur -= timedelta(days=1)
        return streak

    @staticmethod
    def calc_best_streak(dates):
        if not dates:
            return 0
        days = sorted({date.fromisoformat(d) for d in dates})
        best = cur = 1
        for i in range(1, len(days)):
            if (days[i] - days[i - 1]).days == 1:
                cur += 1
                best = max(best, cur)
            else:
                cur = 1
        return best

    # ------------------------------------------------------------ 汇总
    def summary(self, user_id, today=None):
        today = today or date.today()
        today_s = today.strftime(DATE_FMT)
        week_from, week_to = week_range(today)
        month_from, month_to = month_range(today)
        dmap = self.daily_map(user_id)
        records = self.focus_records(user_id)
        plants = self.storage.list_plants(user_id=user_id)

        def sum_minutes(lo, hi):
            return sum(v["minutes"] for d, v in dmap.items() if lo <= d <= hi)

        def sum_count(lo, hi):
            return sum(v["count"] for d, v in dmap.items() if lo <= d <= hi)

        today_min = dmap.get(today_s, {}).get("minutes", 0)
        today_cnt = dmap.get(today_s, {}).get("count", 0)
        total_min = sum(v["minutes"] for v in dmap.values())
        total_cnt = len(records)
        dates = list(dmap.keys())
        mature = sum(1 for p in plants if p["stage"] == "已成熟")
        withered = sum(1 for p in plants if p["stage"] == "已枯萎")
        goal_days = sum(1 for v in dmap.values() if v["minutes"] > 0)
        return {
            "today_date": today_s,
            "today_minutes": today_min, "today_count": today_cnt,
            "week_minutes": sum_minutes(week_from, week_to), "week_count": sum_count(week_from, week_to),
            "month_minutes": sum_minutes(month_from, month_to), "month_count": sum_count(month_from, month_to),
            "total_minutes": total_min, "total_count": total_cnt,
            "streak": self.calc_streak(dates, today),
            "best_streak": self.calc_best_streak(dates),
            "active_days": len(dates),
            "avg_per_day": round(total_min / len(dates), 1) if dates else 0,
            "total_plants": len(plants), "mature_plants": mature, "withered_plants": withered,
            "max_daily_count": max((v["count"] for v in dmap.values()), default=0),
            "max_daily_minutes": max((v["minutes"] for v in dmap.values()), default=0),
        }

    # ------------------------------------------------------------ 图表数据
    def daily_bars(self, user_id, days=7, today=None):
        """近 N 天每日专注分钟数（柱状图）。"""
        today = today or date.today()
        dmap = self.daily_map(user_id)
        start = today - timedelta(days=days - 1)
        bars = []
        for d in date_range_days(start, today):
            key = d.strftime(DATE_FMT)
            bars.append({
                "date": key, "label": d.strftime("%m-%d"), "weekday": "一二三四五六日"[d.weekday()],
                "minutes": dmap.get(key, {}).get("minutes", 0),
                "count": dmap.get(key, {}).get("count", 0),
            })
        return bars

    def heatmap(self, user_id, weeks=16, today=None):
        """近 N 周热力图数据：按周排列的格子，每格含日期 / 分钟 / 等级 0~4。"""
        today = today or date.today()
        dmap = self.daily_map(user_id)
        monday_this_week = today - timedelta(days=today.weekday())
        start = monday_this_week - timedelta(weeks=weeks - 1)

        def level_of(minutes):
            if minutes <= 0:
                return 0
            if minutes < 50:
                return 1
            if minutes < 100:
                return 2
            if minutes < 150:
                return 3
            return 4

        cells = []
        for w in range(weeks):
            week_days = []
            for d in range(7):
                day = start + timedelta(weeks=w, days=d)
                key = day.strftime(DATE_FMT)
                minutes = dmap.get(key, {}).get("minutes", 0)
                week_days.append({
                    "date": key, "minutes": minutes,
                    "count": dmap.get(key, {}).get("count", 0),
                    "level": level_of(minutes), "is_future": day > today,
                })
            cells.append(week_days)
        return {"weeks": weeks, "start": start.strftime(DATE_FMT), "end": today.strftime(DATE_FMT), "cells": cells}

    # ------------------------------------------------------------ 目标完成度
    def goal_progress(self, user_id):
        today = date.today()
        dmap = self.daily_map(user_id)
        week_from, week_to = week_range(today)
        month_from, month_to = month_range(today)
        today_s = today.strftime(DATE_FMT)

        def current(period):
            if period == "日":
                return dmap.get(today_s, {}).get("minutes", 0)
            if period == "周":
                return sum(v["minutes"] for d, v in dmap.items() if week_from <= d <= week_to)
            return sum(v["minutes"] for d, v in dmap.items() if month_from <= d <= month_to)

        result = []
        for g in self.storage.list_goals(user_id=user_id):
            cur = current(g["period"])
            target = max(1, int(g["target_minutes"]))
            row = dict(g)
            row["current_minutes"] = cur
            row["percent"] = min(100, round(cur * 100 / target))
            row["remaining_minutes"] = max(0, target - cur)
            result.append(row)
        return result