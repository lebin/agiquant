#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/admin/pages/studio.py

"""
策略工坊页面
"""

from fastapi import Request
from fastapi_amis_admin.admin import PageAdmin
from fastapi_amis_admin.amis.components import Page, Grid, Column, Card, Editor, Button, Tabs, TabPane
from src.admin.site import admin_site


@admin_site.register_admin
class StudioAdmin(PageAdmin):
    """策略工坊"""
    page_schema = '策略工坊'
    page_path = '/studio'
    icon = 'bi-pencil'

    async def get_page(self, request: Request) -> Page:
        return Page(
            title='策略工坊',
            body=[
                Grid(
                    columns=[
                        Column(
                            md=3,
                            body=Card(
                                title='我的策略',
                                body="""
                                <ul class="list-group">
                                    <li class="list-group-item d-flex justify-content-between align-items-center">
                                        趋势策略
                                        <span class="badge bg-primary rounded-pill">运行中</span>
                                    </li>
                                    <li class="list-group-item d-flex justify-content-between align-items-center">
                                        反转策略
                                        <span class="badge bg-secondary rounded-pill">草稿</span>
                                    </li>
                                    <li class="list-group-item">+ 新建策略</li>
                                </ul>
                                """
                            )
                        ),
                        Column(
                            md=9,
                            body=Card(
                                title='策略编辑器',
                                body="""
                                <div style="height: 400px; background: #1e1e1e; color: #d4d4d4; padding: 20px; border-radius: 4px; font-family: monospace;">
                                    <div>from src.core.strategy.base_strategy import BaseStrategy</div>
                                    <div>from src.core.models.signal import TradingSignal, SignalAction</div>
                                    <div><br></div>
                                    <div>class MyStrategy(BaseStrategy):</div>
                                    <div style="padding-left: 20px;">STRATEGY_ID = "my_custom_strategy"</div>
                                    <div><br></div>
                                    <div style="padding-left: 20px;">def on_bar(self, bar):</div>
                                    <div style="padding-left: 40px;"># 策略逻辑</div>
                                    <div style="padding-left: 40px;">return None</div>
                                </div>
                                <div class="mt-3">
                                    <button class="btn btn-primary">保存草稿</button>
                                    <button class="btn btn-warning">验证</button>
                                    <button class="btn btn-success">部署运行</button>
                                </div>
                                """
                            )
                        ),
                    ]
                ),
                Grid(
                    columns=[
                        Column(
                            md=12,
                            body=Card(
                                title='输出日志',
                                body='<div style="height: 100px; background: #1e1e1e; color: #4fc3f7; padding: 10px; border-radius: 4px; font-family: monospace; font-size: 12px;">INFO: 策略验证通过</div>'
                            )
                        ),
                    ],
                    className='mt-4'
                ),
            ]
        )