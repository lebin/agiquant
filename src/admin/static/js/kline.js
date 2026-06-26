/* File: src/admin/static/agiquant/js/kline.js */

/**
 * AgiQuant Admin K线图交互脚本
 * 
 * 功能：
 * 1. 加载K线数据并渲染
 * 2. 品种切换
 * 3. 周期切换
 * 4. 自适应
 */

(function() {
    'use strict';

    var klineChart = null;

    // ============================================================
    // K线数据加载
    // ============================================================

    /**
     * 加载K线数据并渲染
     * @param {string} symbol - 品种代码
     * @param {string} period - K线周期
     */
    function loadKlineData(symbol, period) {
        var url = '/admin/api/kline/data/?symbol=' + encodeURIComponent(symbol) +
                  '&period=' + period + '&limit=100';

        fetch(url)
            .then(function(response) { return response.json(); })
            .then(function(data) {
                if (data.code === 0 && data.data && data.data.data) {
                    renderKline(data.data.data, symbol);
                } else {
                    console.warn('加载K线数据失败:', data.message);
                }
            })
            .catch(function(error) {
                console.warn('加载K线数据失败:', error);
            });
    }

    // ============================================================
    // K线图渲染
    // ============================================================

    /**
     * 渲染K线图
     * @param {Array} data - K线数据
     * @param {string} symbol - 品种代码
     */
    function renderKline(data, symbol) {
        var dom = document.getElementById('kline-chart');
        if (!dom) return;

        if (!klineChart) {
            klineChart = echarts.init(dom);
        }

        var dates = [];
        var ohlc = [];
        var volumes = [];

        for (var i = 0; i < data.length; i++) {
            var item = data[i];
            dates.push(item.timestamp);
            ohlc.push([item.open, item.close, item.low, item.high]);
            volumes.push(item.volume);
        }

        var option = {
            tooltip: {
                trigger: 'axis',
                axisPointer: {
                    type: 'cross'
                }
            },
            grid: [
                {
                    left: '3%',
                    right: '4%',
                    top: '5%',
                    height: '68%',
                    containLabel: true
                },
                {
                    left: '3%',
                    right: '4%',
                    top: '77%',
                    height: '15%',
                    containLabel: true
                }
            ],
            xAxis: [
                {
                    type: 'category',
                    data: dates,
                    boundaryGap: false,
                    gridIndex: 0
                },
                {
                    type: 'category',
                    data: dates,
                    boundaryGap: false,
                    gridIndex: 1
                }
            ],
            yAxis: [
                {
                    type: 'value',
                    gridIndex: 0,
                    scale: true,
                    splitLine: {
                        lineStyle: {
                            color: '#f0f0f0'
                        }
                    }
                },
                {
                    type: 'value',
                    gridIndex: 1,
                    splitLine: {
                        show: false
                    }
                }
            ],
            series: [
                {
                    name: 'K线',
                    type: 'candlestick',
                    data: ohlc,
                    xAxisIndex: 0,
                    yAxisIndex: 0,
                    itemStyle: {
                        color: '#ef5350',
                        color0: '#26a69a',
                        borderColor: '#ef5350',
                        borderColor0: '#26a69a'
                    }
                },
                {
                    name: '成交量',
                    type: 'bar',
                    data: volumes,
                    xAxisIndex: 1,
                    yAxisIndex: 1,
                    itemStyle: {
                        color: '#409EFF'
                    }
                }
            ]
        };

        klineChart.setOption(option);
        klineChart.resize();

        // 窗口自适应
        window.addEventListener('resize', function() {
            if (klineChart) klineChart.resize();
        });
    }

    // ============================================================
    // 周期切换
    // ============================================================

    /**
     * 切换K线周期
     * @param {Event} event - 点击事件
     */
    function switchPeriod(event) {
        var btn = event.target;
        var period = btn.dataset.period;

        // 更新按钮状态
        document.querySelectorAll('.period-btn').forEach(function(b) {
            b.classList.remove('active');
        });
        btn.classList.add('active');

        // 重新加载数据
        var symbol = document.getElementById('symbol-select').value;
        loadKlineData(symbol, period);
    }

    // ============================================================
    // 品种切换
    // ============================================================

    /**
     * 切换品种
     * @param {Event} event - 变更事件
     */
    function switchSymbol(event) {
        var symbol = event.target.value;
        var period = document.querySelector('.period-btn.active').dataset.period || '1d';
        loadKlineData(symbol, period);
    }

    // ============================================================
    // 刷新
    // ============================================================

    /**
     * 刷新K线数据
     */
    function refreshKline() {
        var symbol = document.getElementById('symbol-select').value;
        var period = document.querySelector('.period-btn.active').dataset.period || '1d';
        loadKlineData(symbol, period);
    }

    // ============================================================
    // 初始化
    // ============================================================

    /**
     * 初始化K线图
     */
    function initKline() {
        // 默认从 URL 获取品种，或使用第一个
        var defaultSymbol = document.querySelector('#symbol-select option[selected]')?.value || 'BTC_USDT';
        var defaultPeriod = document.querySelector('.period-btn.active')?.dataset.period || '1d';

        // 绑定事件
        document.querySelectorAll('.period-btn').forEach(function(btn) {
            btn.addEventListener('click', switchPeriod);
        });

        document.getElementById('symbol-select').addEventListener('change', switchSymbol);
        document.getElementById('refresh-btn').addEventListener('click', refreshKline);

        // 加载数据
        loadKlineData(defaultSymbol, defaultPeriod);
    }

    // DOM 加载完成后初始化
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initKline);
    } else {
        initKline();
    }

})();