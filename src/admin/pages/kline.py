#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later
# File: src/admin/pages/kline.py

"""
K线图页面
"""

from fastapi import Request
from fastapi_amis_admin.admin import PageAdmin
from fastapi_amis_admin.amis.components import Page, Grid, Column, Card, Select, Chart
from src.admin.site import admin_site
import httpx


@admin_site.register_admin
class KlineAdmin(PageAdmin):
    """K线图"""
    page_schema = 'K线图'
    page_path = '/kline'
    icon = 'bi-graph-up'

    async def get_page(self, request: Request) -> Page:
        symbol = request.query_params.get('symbol', 'BTC_USDT')

        # 获取K线数据
        async with httpx.AsyncClient(base_url="http://localhost:8000") as client:
            try:
                kline_resp = await client.get(
                    f"/api/v1/market/kline/{symbol}",
                    params={"period": "1d", "limit": 100}
                )
                kline_data = kline_resp.json()
            except:
                kline_data = {"data": []}

        return Page(
            title=f'K线图 - {symbol}',
            body=[
                Grid(
                    columns=[
                        Column(
                            md=3,
                            body=Select(
                                name='symbol',
                                label='品种',
                                options=[
                                    {"label": "BTC/USDT", "value": "BTC_USDT"},
                                    {"label": "ETH/USDT", "value": "ETH_USDT"},
                                    {"label": "沪深300", "value": "CSI300"},
                                ],
                                value=symbol,
                                onChange=f"window.location.href='/kline?symbol=${{event.value}}'"
                            )
                        ),
                        Column(
                            md=3,
                            body=Select(
                                name='period',
                                label='周期',
                                options=[
                                    {"label": "日线", "value": "1d"},
                                    {"label": "周线", "value": "1w"},
                                    {"label": "月线", "value": "1M"},
                                ],
                                value='1d'
                            )
                        ),
                    ],
                    className='mb-4'
                ),
                Card(
                    title='K线图',
                    body=f'<div id="kline-chart" style="height: 500px;" data-symbol="{symbol}"></div>',
                )
            ]
        )