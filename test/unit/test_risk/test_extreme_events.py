#!/usr/bin/env python3
"""极端事件处理测试"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from src.core.risk.extreme_event_handler import ExtremeEventHandler, ExtremeEventType


class TestExtremeEventHandler:
    def setup_method(self):
        self.handler = ExtremeEventHandler()

    def test_gap_down_limit(self):
        result = self.handler.handle_gap_limit("jm2609", "long", 1200, 1250, True)
        assert result.event_type == ExtremeEventType.GAP_DOWN_LIMIT
        assert result.action == "HOLD_STOP_LOSS_ORDER"

    def test_network_down(self):
        result = self.handler.handle_network_down()
        assert result.action == "FREEZE_ORDERS"
        assert self.handler.is_frozen() is True

    def test_unfreeze(self):
        self.handler.handle_network_down()
        self.handler.unfreeze()
        assert self.handler.is_frozen() is False

    def test_system_crash(self):
        result = self.handler.handle_system_crash()
        assert result.requires_manual_intervention is True
