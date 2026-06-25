#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/admin/pages/dashboard.py

"""
仪表盘页面
"""

from fastapi import Request
from fastapi_amis_admin.admin import PageAdmin
from fastapi_amis_admin.amis.components import Page, Grid, Column, Card, Chart, ChartConfig

from src.admin.site import admin_site
import httpx


@admin_site.register_admin
class DashboardAdmin(PageAdmin):
    """仪表盘"""
    page_schema = '仪表盘'
    page_path = '/dashboard'
    icon = 'bi-speedometer2'

    async def get_page(self, request: Request) -> Page:
        # 调用 FastAPI API 获取数据（通过内部 HTTP 调用）
        async with httpx.AsyncClient(base_url="http://localhost:8000") as client:
            try:
                summary_resp = await client.get("/api/v1/portfolio/summary")
                summary = summary_resp.json()
            except:
                summary = {
                    "total_equity": 0,
                    "cash": 0,
                    "market_value": 0,
                    "total_return": 0,
                    "positions_count": 0
                }

        return Page(
            title='仪表盘',
            body=[
                # 统计卡片
                Grid(
                    columns=[
                        Column(
                            md=3,
                            body=Card(
                                title='总资产',
                                body=f'¥{summary.get("total_equity", 0):,.2f}',
                                className='text-center'
                            )
                        ),
                        Column(
                            md=3,
                            body=Card(
                                title='持仓市值',
                                body=f'¥{summary.get("market_value", 0):,.2f}',
                                className='text-center'
                            )
                        ),
                        Column(
                            md=3,
                            body=Card(
                                title='可用资金',
                                body=f'¥{summary.get("cash", 0):,.2f}',
                                className='text-center'
                            )
                        ),
                        Column(
                            md=3,
                            body=Card(
                                title='总收益率',
                                body=f'{summary.get("total_return", 0):.2f}%',
                                className='text-center'
                            )
                        ),
                    ],
                    className='mb-4'
                ),
                # 图表占位
                Card(
                    title='收益曲线',
                    body='<div id="returns-chart" style="height: 300px;"></div>',
                )
            ]
        )