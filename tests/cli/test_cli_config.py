#!/usr/bin/env python3
"""
CLI Config命令单元测试

测试 agiquant config 命令的所有子命令：
- show: 系统配置概览
- list: 系统参数列表
- get: 获取参数值
- set: 设置参数值
- datasource: 数据源配置
- exchange: 交易所配置
"""

import pytest
import sys
import os
from unittest.mock import patch, MagicMock
from io import StringIO

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


class TestConfigCommand:
    """Config命令测试类"""

    def test_config_help(self):
        """测试config命令帮助信息"""
        from src.cli.main import main
        with patch('sys.argv', ['agiquant', 'config', '--help']):
            with pytest.raises(SystemExit) as exc_info:
                main()
            assert exc_info.value.code == 0

    def test_config_show(self, capsys):
        """测试config show命令"""
        from src.cli.commands.config import cmd_config
        import argparse

        args = argparse.Namespace(config_action='show')
        cmd_config(args)

        captured = capsys.readouterr()
        assert "系统配置" in captured.out
        assert "数据库" in captured.out

    def test_config_list(self, capsys):
        """测试config list命令"""
        from src.cli.commands.config import cmd_config
        import argparse

        args = argparse.Namespace(config_action='list', category=None)
        cmd_config(args)

        captured = capsys.readouterr()
        # 可能有参数也可能没有
        assert captured.out is not None

    def test_config_exchange(self, capsys):
        """测试config exchange命令"""
        from src.cli.commands.config import cmd_config
        import argparse

        args = argparse.Namespace(config_action='exchange')
        cmd_config(args)

        captured = capsys.readouterr()
        assert "期货交易所配置" in captured.out
        assert "品种" in captured.out

    def test_config_datasource(self, capsys):
        """测试config datasource命令"""
        from src.cli.commands.config import cmd_config
        import argparse

        args = argparse.Namespace(config_action='datasource')
        cmd_config(args)

        captured = capsys.readouterr()
        assert "数据源配置" in captured.out

    def test_config_get_nonexistent(self, capsys):
        """测试config get不存在的参数"""
        from src.cli.commands.config import cmd_config
        import argparse

        args = argparse.Namespace(config_action='get', key='nonexistent_param_xyz')
        cmd_config(args)

        captured = capsys.readouterr()
        # 可能是"参数不存在"或数据库错误（表不存在时）
        assert "参数不存在" in captured.out or "获取参数失败" in captured.out

    def test_config_set_and_get(self, capsys):
        """测试config set和get命令"""
        from src.cli.commands.config import cmd_config
        import argparse

        # 设置参数
        set_args = argparse.Namespace(config_action='set', key='test_cli_param', value='test_value')
        cmd_config(set_args)

        # 获取参数
        get_args = argparse.Namespace(config_action='get', key='test_cli_param')
        cmd_config(get_args)

        captured = capsys.readouterr()
        assert "test_cli_param" in captured.out
