-- =====================================================================
-- 专注花园番茄钟 数据库建表脚本（MySQL 8.0）
-- 数据库：focus_garden    字符集：utf8mb4
-- 包含：users / admins / tasks / pomodoro_records / plants /
--       achievements / user_achievements / goals（共 8 张表）
-- =====================================================================
CREATE DATABASE IF NOT EXISTS focus_garden
  DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE focus_garden;

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- ---------------------------------------------------------------------
-- 1. users 用户表
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
  id          INT          NOT NULL AUTO_INCREMENT COMMENT '用户ID（主键，自增）',
  username    VARCHAR(30)  NOT NULL                COMMENT '用户名（唯一）',
  password    VARCHAR(64)  NOT NULL                COMMENT '密码（SHA-256 加盐哈希）',
  nickname    VARCHAR(30)  DEFAULT ''              COMMENT '昵称',
  created_at  DATETIME     NOT NULL                COMMENT '注册时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_users_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- ---------------------------------------------------------------------
-- 2. admins 管理员表
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS admins (
  id          INT          NOT NULL AUTO_INCREMENT COMMENT '管理员ID（主键，自增）',
  username    VARCHAR(30)  NOT NULL                COMMENT '管理员账号（唯一）',
  password    VARCHAR(64)  NOT NULL                COMMENT '密码（SHA-256 加盐哈希）',
  created_at  DATETIME     NOT NULL                COMMENT '创建时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_admins_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='管理员表';

-- ---------------------------------------------------------------------
-- 3. tasks 待办任务表（核心实体表）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tasks (
  id             INT          NOT NULL AUTO_INCREMENT COMMENT '任务ID（主键，自增）',
  user_id        INT          NOT NULL                COMMENT '所属用户ID（外键 -> users.id）',
  title          VARCHAR(100) NOT NULL                COMMENT '任务标题',
  description    VARCHAR(255) DEFAULT ''              COMMENT '任务描述',
  priority       ENUM('高','中','低') NOT NULL DEFAULT '中' COMMENT '优先级',
  status         ENUM('待办','进行中','已完成') NOT NULL DEFAULT '待办' COMMENT '任务状态',
  est_pomodoros  INT          NOT NULL DEFAULT 1      COMMENT '预计番茄数',
  created_at     DATETIME     NOT NULL                COMMENT '创建时间',
  completed_at   DATETIME     NULL                    COMMENT '完成时间',
  PRIMARY KEY (id),
  KEY idx_tasks_user_status (user_id, status),
  CONSTRAINT fk_tasks_user FOREIGN KEY (user_id) REFERENCES users (id)
    ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='待办任务表';

-- ---------------------------------------------------------------------
-- 4. pomodoro_records 番茄记录表
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS pomodoro_records (
  id            INT          NOT NULL AUTO_INCREMENT COMMENT '记录ID（主键，自增）',
  user_id       INT          NOT NULL                COMMENT '所属用户ID（外键 -> users.id）',
  task_id       INT          NULL                    COMMENT '绑定任务ID（外键 -> tasks.id，可空）',
  kind          ENUM('专注','短休息','长休息') NOT NULL DEFAULT '专注' COMMENT '计时类型',
  duration_min  INT          NOT NULL DEFAULT 25     COMMENT '时长（分钟）',
  status        ENUM('完成','放弃') NOT NULL DEFAULT '完成' COMMENT '状态：完成 / 放弃',
  started_at    DATETIME     NOT NULL                COMMENT '开始时间',
  ended_at      DATETIME     NULL                    COMMENT '结束时间',
  note          VARCHAR(255) DEFAULT ''              COMMENT '备注',
  PRIMARY KEY (id),
  KEY idx_records_user_time (user_id, started_at),
  KEY idx_records_task (task_id),
  CONSTRAINT fk_records_user FOREIGN KEY (user_id) REFERENCES users (id)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_records_task FOREIGN KEY (task_id) REFERENCES tasks (id)
    ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='番茄记录表';

-- ---------------------------------------------------------------------
-- 5. plants 花园植物表（与番茄记录关联）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS plants (
  id          INT          NOT NULL AUTO_INCREMENT COMMENT '植物ID（主键，自增）',
  user_id     INT          NOT NULL                COMMENT '所属用户ID（外键 -> users.id）',
  record_id   INT          NULL                    COMMENT '来源番茄记录ID（外键 -> pomodoro_records.id）',
  name        VARCHAR(50)  NOT NULL                COMMENT '植物名称',
  species     VARCHAR(20)  NOT NULL DEFAULT '多肉' COMMENT '植物品种',
  stage       ENUM('生长中','已成熟','已枯萎') NOT NULL DEFAULT '已成熟' COMMENT '生长状态',
  progress    INT          NOT NULL DEFAULT 100    COMMENT '生长进度（0~100）',
  planted_at  DATETIME     NOT NULL                COMMENT '种植时间',
  note        VARCHAR(255) DEFAULT ''              COMMENT '备注',
  PRIMARY KEY (id),
  KEY idx_plants_user (user_id),
  KEY idx_plants_record (record_id),
  CONSTRAINT fk_plants_user FOREIGN KEY (user_id) REFERENCES users (id)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_plants_record FOREIGN KEY (record_id) REFERENCES pomodoro_records (id)
    ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='花园植物表';

-- ---------------------------------------------------------------------
-- 6. achievements 成就 / 徽章表
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS achievements (
  id              INT          NOT NULL AUTO_INCREMENT COMMENT '徽章ID（主键，自增）',
  code            VARCHAR(30)  NOT NULL                COMMENT '徽章编码（唯一）',
  name            VARCHAR(50)  NOT NULL                COMMENT '徽章名称',
  description     VARCHAR(200) DEFAULT ''              COMMENT '徽章描述',
  icon            VARCHAR(10)  DEFAULT '🏅'            COMMENT '图标（emoji）',
  condition_type  VARCHAR(30)  NOT NULL                COMMENT '条件类型（total_focus/streak/...）',
  threshold       INT          NOT NULL DEFAULT 1      COMMENT '条件阈值',
  created_at      DATETIME     NOT NULL                COMMENT '创建时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_achievements_code (code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='成就徽章表';

-- ---------------------------------------------------------------------
-- 7. user_achievements 用户成就关联表
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS user_achievements (
  id              INT       NOT NULL AUTO_INCREMENT COMMENT '关联ID（主键，自增）',
  user_id         INT       NOT NULL                COMMENT '用户ID（外键 -> users.id）',
  achievement_id  INT       NOT NULL                COMMENT '徽章ID（外键 -> achievements.id）',
  unlocked_at     DATETIME  NOT NULL                COMMENT '解锁时间',
  PRIMARY KEY (id),
  UNIQUE KEY uk_user_achievement (user_id, achievement_id),
  KEY idx_ua_achievement (achievement_id),
  CONSTRAINT fk_ua_user FOREIGN KEY (user_id) REFERENCES users (id)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_ua_ach FOREIGN KEY (achievement_id) REFERENCES achievements (id)
    ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户成就关联表';

-- ---------------------------------------------------------------------
-- 8. goals 专注目标表（统计面板模块使用）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS goals (
  id              INT          NOT NULL AUTO_INCREMENT COMMENT '目标ID（主键，自增）',
  user_id         INT          NOT NULL                COMMENT '用户ID（外键 -> users.id）',
  period          ENUM('日','周','月') NOT NULL DEFAULT '日' COMMENT '目标周期',
  target_minutes  INT          NOT NULL DEFAULT 120    COMMENT '目标专注分钟数',
  note            VARCHAR(100) DEFAULT ''              COMMENT '备注',
  created_at      DATETIME     NOT NULL                COMMENT '创建时间',
  PRIMARY KEY (id),
  KEY idx_goals_user (user_id),
  CONSTRAINT fk_goals_user FOREIGN KEY (user_id) REFERENCES users (id)
    ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='专注目标表';

SET FOREIGN_KEY_CHECKS = 1;

-- =====================================================================
-- 初始数据
-- =====================================================================
-- 默认管理员：admin / admin123
INSERT IGNORE INTO admins (username, password, created_at) VALUES
('admin', 'e4db0996b42577714f9c0fe2ead33cfb3b2ee77b4ae1ecf2f13b5d308f2bebb5', NOW());

-- 默认徽章（10 枚）
INSERT IGNORE INTO achievements (code, name, description, icon, condition_type, threshold, created_at) VALUES
('first_sprout',      '初芽',       '完成第 1 个番茄，种下第一棵植物', '🌱', 'total_focus',   1,   NOW()),
('little_gardener',   '小园丁',     '累计完成 10 个番茄',             '🌿', 'total_focus',   10,  NOW()),
('focus_master',      '专注大师',   '累计完成 100 个番茄',            '🌳', 'total_focus',   100, NOW()),
('three_days',        '三日不辍',   '连续专注 3 天',                  '🔥', 'streak',        3,   NOW()),
('seven_days',        '七日之约',   '连续专注 7 天，让花园连成一片',  '🏅', 'streak',        7,   NOW()),
('tomato_harvester',  '番茄收割机', '单日完成 8 个番茄',              '🍅', 'daily_count',   8,   NOW()),
('deep_focus',        '深度专注',   '单日专注满 240 分钟',            '🧘', 'daily_minutes', 240, NOW()),
('early_bird',        '早起园丁',   '早上 8 点前完成一次专注',        '🌅', 'early_bird',    1,   NOW()),
('night_owl',         '夜猫子',     '晚上 22 点后完成一次专注',       '🦉', 'night_owl',     1,   NOW()),
('task_finisher',     '任务终结者', '累计完成 5 个待办任务',          '✅', 'task_done',     5,   NOW());

-- 演示用户：garden / 123456（可选执行）
-- INSERT IGNORE INTO users (username, password, nickname, created_at) VALUES
-- ('garden', '57c887170fb9e41208ba7eee631af547eff627d079591a6dda8db741f2c9cbee', '小园丁', NOW());