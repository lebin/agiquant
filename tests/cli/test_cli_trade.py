#!/usr/bin/env python3
"""
CLI Trade命令单元测试

测试 agiquant trade 命令的所有子命令：
- plan: 交易计划管理
- sim: 仿真交易管理
- signal: 交易信号审批
- scheduler: 调度器管理
"""

import pytest
import sys
import os
from unittest.mock import patch, MagicMock
from io import StringIO

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


class TestTradeCommand:
    """Trade命令测试类"""

    def test_trade_help(self):
        """测试trade命令帮助信息"""
        from src.cli.main import main
        with patch('sys.argv', ['agiquant', 'trade', '--help']):
            with pytest.raises(SystemExit) as exc_info:
                main()
            assert exc_info.value.code == 0

    def test_trade_plan_help(self):
        """测试trade plan子命令帮助"""
        from src.cli.main import main
        with patch('sys.argv', ['agiquant', 'trade', 'plan', '--help']):
            with pytest.raises(SystemExit) as exc_info:
                main()
            assert exc_info.value.code == 0

    def test_trade_sim_help(self):
        """测试trade sim子命令帮助"""
        from src.cli.main import main
        with patch('sys.argv', ['agiquant', 'trade', 'sim', '--help']):
            with pytest.raises(SystemExit) as exc_info:
                main()
            assert exc_info.value.code == 0

    def test_trade_signal_help(self):
        """测试trade signal子命令帮助"""
        from src.cli.main import main
        with patch('sys.argv', ['agiquant', 'trade', 'signal', '--help']):
            with pytest.raises(SystemExit) as exc_info:
                main()
            assert exc_info.value.code == 0

    def test_trade_scheduler_help(self):
        """测试trade scheduler子命令帮助"""
        from src.cli.main import main
        with patch('sys.argv', ['agiquant', 'trade', 'scheduler', '--help']):
            with pytest.raises(SystemExit) as exc_info:
                main()
            assert exc_info.value.code == 0


class TestTradePlan:
    """Trade Plan子命令测试"""

    def test_plan_list(self, capsys):
        """测试plan list命令"""
        from src.cli.commands.trade import cmd_trade
        import argparse

        args = argparse.Namespace(
            trade_action='plan',
            plan_action='list',
            status=None,
            user='default'
        )
        cmd_trade(args)

        captured = capsys.readouterr()
        assert "交易计划列表" in captured.out

    def test_plan_create_and_list(self, capsys):
        """测试plan create和list命令"""
        from src.cli.commands.trade import cmd_trade
        import argparse
        import uuid

        unique_name = f"测试计划_{uuid.uuid4().hex[:6]}"

        # 创建计划
        create_args = argparse.Namespace(
            trade_action='plan',
            plan_action='create',
            name=unique_name,
            mode='simulation',
            capital=100000,
            strategies='s_v95_long_rule1_support',
            user='default'
        )
        cmd_trade(create_args)

        # 列出计划
        list_args = argparse.Namespace(
            trade_action='plan',
            plan_action='list',
            status=None,
            user='default'
        )
        cmd_trade(list_args)

        captured = capsys.readouterr()
        assert unique_name in captured.out

    def test_scheduler_status(self, capsys):
        """测试scheduler status命令"""
        from src.cli.commands.trade import cmd_trade
        import argparse

        args = argparse.Namespace(
            trade_action='scheduler',
            scheduler_action='status'
        )
        cmd_trade(args)

        captured = capsys.readouterr()
        assert "调度器状态" in captured.out

    def test_signal_list(self, capsys):
        """测试signal list命令"""
        from src.cli.commands.trade import cmd_trade
        import argparse

        args = argparse.Namespace(
            trade_action='signal',
            signal_action='list'
        )
        cmd_trade(args)

        captured = capsys.readouterr()
        # 可能有信号也可能没有
        assert "待审批信号" in captured.out or "暂无" in captured.out


class TestTradeSim:
    """Trade Sim子命令测试"""

    def test_sim_results(self, capsys):
        """测试sim results命令"""
        from src.cli.commands.trade import cmd_trade
        import argparse

        args = argparse.Namespace(
            trade_action='sim',
            sim_action='results',
            user='default',
            limit=10
        )
        cmd_trade(args)

        captured = capsys.readouterr()
        assert "仿真交易结果" in captured.out
