# -*- coding: utf-8 -*-
"""系统默认常量数据：徽章定义、植物品种、条件类型说明。"""

# 植物品种（GUI 中按品种绘制不同的简笔植物）
SPECIES_LIST = ["向日葵", "仙人掌", "多肉", "玫瑰", "竹子", "郁金香"]

# 徽章条件类型（管理端新增 / 编辑徽章时可选）
CONDITION_TYPES = {
    "total_focus": "累计完成番茄数",
    "streak": "连续专注天数",
    "daily_count": "单日最多完成番茄数",
    "daily_minutes": "单日最多专注分钟数",
    "plant_total": "花园植物总数",
    "early_bird": "早上 8 点前完成专注",
    "night_owl": "晚上 22 点后完成专注",
    "task_done": "已完成任务数",
}

# 默认徽章（首次初始化数据库时自动写入）
DEFAULT_ACHIEVEMENTS = [
    {"code": "first_sprout", "name": "初芽", "icon": "🌱",
     "description": "完成第 1 个番茄，种下第一棵植物", "condition_type": "total_focus", "threshold": 1},
    {"code": "little_gardener", "name": "小园丁", "icon": "🌿",
     "description": "累计完成 10 个番茄", "condition_type": "total_focus", "threshold": 10},
    {"code": "focus_master", "name": "专注大师", "icon": "🌳",
     "description": "累计完成 100 个番茄", "condition_type": "total_focus", "threshold": 100},
    {"code": "three_days", "name": "三日不辍", "icon": "🔥",
     "description": "连续专注 3 天", "condition_type": "streak", "threshold": 3},
    {"code": "seven_days", "name": "七日之约", "icon": "🏅",
     "description": "连续专注 7 天，让花园连成一片", "condition_type": "streak", "threshold": 7},
    {"code": "tomato_harvester", "name": "番茄收割机", "icon": "🍅",
     "description": "单日完成 8 个番茄", "condition_type": "daily_count", "threshold": 8},
    {"code": "deep_focus", "name": "深度专注", "icon": "🧘",
     "description": "单日专注满 240 分钟", "condition_type": "daily_minutes", "threshold": 240},
    {"code": "early_bird", "name": "早起园丁", "icon": "🌅",
     "description": "早上 8 点前完成一次专注", "condition_type": "early_bird", "threshold": 1},
    {"code": "night_owl", "name": "夜猫子", "icon": "🦉",
     "description": "晚上 22 点后完成一次专注", "condition_type": "night_owl", "threshold": 1},
    {"code": "task_finisher", "name": "任务终结者", "icon": "✅",
     "description": "累计完成 5 个待办任务", "condition_type": "task_done", "threshold": 5},
]