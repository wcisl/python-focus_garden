# -*- coding: utf-8 -*-
"""AppContext：把各个 Service 组装在一起，GUI 与 CLI 共用同一套业务层。"""
from services.achievement_service import AchievementService
from services.auth_service import AuthService, ServiceError
from services.backup_service import BackupService
from services.data_service import DataService
from services.garden_service import GardenService
from services.goal_service import GoalService
from services.pomodoro_service import PomodoroService
from services.stats_service import StatsService
from services.task_service import TaskService


class AppContext:
    def __init__(self, storage, notice=""):
        self.storage = storage
        self.notice = notice or ""
        self.auth = AuthService(storage)
        self.tasks = TaskService(storage)
        self.garden = GardenService(storage)
        self.goals = GoalService(storage)
        self.stats = StatsService(storage)
        self.achievements = AchievementService(storage)
        self.pomodoro = PomodoroService(storage)
        self.data = DataService(storage)
        self.backup = BackupService(storage, self.data)


__all__ = [
    "AppContext", "ServiceError", "AuthService", "TaskService", "GardenService", "GoalService",
    "StatsService", "AchievementService", "PomodoroService", "DataService", "BackupService",
]