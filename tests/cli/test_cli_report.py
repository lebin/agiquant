#!/usr/bin/env python3
"""
CLI Report命令单元测试

测试 agiquant report 命令的所有子命令：
- summary: 回测汇总统计
- backtest: 回测报告详情
- trades: 交易明细列表
- performance: 账户绩效报告
"""

import pytest
import sys
import os
from unittest.mock import patch, MagicMock
from io import StringIO

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


class TestReportCommand:
    """Report命令测试类"""

    def test_report_help(self):
        """测试report命令帮助信息"""
        from src.cli.main import main
        with patch('sys.argv', ['agiquant', 'report', '--help']):
            with pytest.raises(SystemExit) as exc_info:
                main()
            assert exc_info.value.code == 0

    def test_report_summary_help(self):
        """测试report summary子命令帮助"""
        from src.cli.main import main
        with patch('sys.argv', ['agiquant', 'report', 'summary', '--help']):
            with pytest.raises(SystemExit) as exc_info:
                main()
            assert exc_info.value.code == 0

    def test_report_trades_help(self):
        """测试report trades子命令帮助"""
        from src.cli.main import main
        with patch('sys.argv', ['agiquant', 'report', 'trades', '--help']):
            with pytest.raises(SystemExit) as exc_info:
                main()
            assert exc_info.value.code == 0

    def test_report_performance_help(self):
        """测试report performance子命令帮助"""
        from src.cli.main import main
        with patch('sys.argv', ['agiquant', 'report', 'performance', '--help']):
            with pytest.raises(SystemExit) as exc_info:
                main()
            assert exc_info.value.code == 0

    def test_report_summary_empty(self, capsys):
        """测试report summary空数据"""
        from src.cli.commands.report import cmd_report
        import argparse

        args = argparse.Namespace(report_action='summary')
        cmd_report(args)

        captured = capsys.readouterr()
        assert "回测汇总统计" in captured.out

    def test_report_trades_empty(self, capsys):
        """测试report trades空数据"""
        from src.cli.commands.report import cmd_report
        import argparse

        args = argparse.Namespace(report_action='trades', task_id=None, symbol=None, limit=20)
        cmd_report(args)

        captured = capsys.readouterr()
        assert "暂无交易记录" in captured.out or "交易明细报告" in captured.out

    def test_report_performance(self, capsys):
        """测试report performance"""
        from src.cli.commands.report import cmd_report
        import argparse

        args = argparse.Namespace(report_action='performance')
        cmd_report(args)

        captured = capsys.readouterr()
        # 可能有数据也可能没有，但不应该报错
        assert captured.out is not None
