# -*- coding: utf-8 -*-
"""专注花园番茄钟 · 统一入口。

用法：
    python main.py                 # 启动 PyQt6 桌面界面
    python main.py --cli start 25  # 控制台番茄钟（GUI 与 CLI 共用同一套 Service 层）
    python main.py --cli stats     # 控制台查看统计
    python main.py --cli --help    # 查看全部子命令
"""
import sys


def main():
    if "--cli" in sys.argv[1:]:
        from cli.app import run_cli
        sys.exit(run_cli(sys.argv[1:]))
    from gui.app import run_gui
    sys.exit(run_gui())


if __name__ == "__main__":
    main()