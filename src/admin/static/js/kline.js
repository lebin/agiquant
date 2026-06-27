/* File: src/admin/static/js/kline.js */

/**
 * AgiQuant K线图交互脚本（专业版）
 *
 * 功能：
 * 1. K线图表渲染（ECharts 5，中国市场红涨绿跌）
 * 2. MA均线（MA5/MA10/MA20/MA60）
 * 3. 成交量（颜色跟随K线方向）
 * 4. 技术指标副图（MACD/RSI 可切换）
 * 5. 十字光标 + OHLCV详情浮窗
 * 6. dataZoom 滚动缩放
 * 7. 品种搜索自动补全
 * 8. 周期切换（1m~1M 共9个）
 * 9. 全屏模式
 */

(function () {
    'use strict';

    var chart = null;
    var currentSymbol = '';
    var currentPeriod = '1d';
    var searchTimer = null;
    var resizeHandler = null;
    var currentIndicator = 'volume';

    // ============================================================
    // 技术指标计算
    // ============================================================

    function calculateMA(data, period) {
        var result = [];
        for (var i = 0; i < data.length; i++) {
            if (i < period - 1) {
                result.push(null);
                continue;
            }
            var sum = 0;
            for (var j = 0; j < period; j++) {
                sum += data[i - j];
            }
            result.push(+(sum / period).toFixed(2));
        }
        return result;
    }

    function calculateEMA(data, period) {
        var k = 2 / (period + 1);
        var ema = [data[0]];
        for (var i = 1; i < data.length; i++) {
            ema.push(data[i] * k + ema[i - 1] * (1 - k));
        }
        return ema;
    }

    function calculateMACD(closes, fast, slow, signal) {
        fast = fast || 12;
        slow = slow || 26;
        signal = signal || 9;
        var emaFast = calculateEMA(closes, fast);
        var emaSlow = calculateEMA(closes, slow);
        var dif = [];
        for (var i = 0; i < closes.length; i++) {
            dif.push(+(emaFast[i] - emaSlow[i]).toFixed(4));
        }
        var dea = calculateEMA(dif, signal);
        var macd = [];
        for (var i = 0; i < closes.length; i++) {
            macd.push(+((dif[i] - dea[i]) * 2).toFixed(4));
        }
        return { dif: dif, dea: dea.map(function (v) { return +v.toFixed(4); }), macd: macd };
    }

    function calculateRSI(closes, period) {
        period = period || 14;
        var result = [];
        var gains = [0];
        var losses = [0];
        for (var i = 1; i < closes.length; i++) {
            var diff = closes[i] - closes[i - 1];
            gains.push(diff > 0 ? diff : 0);
            losses.push(diff < 0 ? -diff : 0);
        }
        for (var i = 0; i < closes.length; i++) {
            if (i < period) {
                result.push(null);
                continue;
            }
            var avgGain = 0, avgLoss = 0;
            for (var j = i - period + 1; j <= i; j++) {
                avgGain += gains[j];
                avgLoss += losses[j];
            }
            avgGain /= period;
            avgLoss /= period;
            if (avgLoss === 0) {
                result.push(100);
            } else {
                var rs = avgGain / avgLoss;
                result.push(+(100 - 100 / (1 + rs)).toFixed(2));
            }
        }
        return result;
    }

    // ============================================================
    // 数据加载
    // ============================================================

    function loadKlineData() {
        var symbol = document.getElementById('symbol-input').value;
        if (!symbol) return;

        var periodBtn = document.querySelector('.period-btn.active');
        var period = periodBtn ? periodBtn.dataset.period : '1d';
        currentSymbol = symbol;
        currentPeriod = period;

        showLoading();

        var url = '/admin/api/kline/data/?symbol=' + encodeURIComponent(symbol) +
            '&period=' + period + '&limit=300';

        fetch(url)
            .then(function (r) { return r.json(); })
            .then(function (resp) {
                var klineData = resp.data || resp;
                if (klineData && klineData.data && klineData.data.length > 0) {
                    hideLoading();
                    renderKline(klineData.data, symbol);
                    updateInfoBar(klineData.data);
                } else {
                    showNoData(symbol);
                }
            })
            .catch(function (err) {
                console.error('加载K线数据失败:', err);
                showError('网络错误，请检查连接');
            });
    }

    function showLoading() {
        var dom = document.getElementById('kline-chart');
        if (chart) {
            chart.showLoading({
                text: '加载中...',
                color: '#409EFF',
                maskColor: 'rgba(255,255,255,0.8)',
                fontSize: 14,
            });
        }
    }

    function hideLoading() {
        if (chart) chart.hideLoading();
    }

    function showNoData(symbol) {
        if (chart) chart.clear();
        var dom = document.getElementById('kline-chart');
        dom.innerHTML = '<div class="empty-state" style="height:100%;display:flex;align-items:center;justify-content:center;flex-direction:column;"><div class="empty-icon">📊</div><div>暂无 ' + escapeHtml(symbol) + ' 的K线数据</div></div>';
    }

    function showError(msg) {
        if (chart) chart.clear();
        var dom = document.getElementById('kline-chart');
        dom.innerHTML = '<div class="empty-state" style="height:100%;display:flex;align-items:center;justify-content:center;flex-direction:column;"><div class="empty-icon">⚠️</div><div>' + msg + '</div></div>';
    }

    function escapeHtml(str) {
        if (!str) return '';
        return String(str).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }

    // ============================================================
    // 图表渲染
    // ============================================================

    function renderKline(data, symbol) {
        var dom = document.getElementById('kline-chart');
        if (!dom) return;

        if (!chart) {
            chart = echarts.init(dom, null, { renderer: 'canvas' });
        } else {
            dom.innerHTML = '';
        }

        var dates = [];
        var ohlc = [];
        var closes = [];
        var volumes = [];
        var volColors = [];

        for (var i = 0; i < data.length; i++) {
            var item = data[i];
            var ts = item.timestamp;
            if (ts && ts.length > 10) {
                ts = ts.substring(0, 10) + ' ' + ts.substring(11, 16);
            }
            dates.push(ts);
            ohlc.push([item.open, item.close, item.low, item.high]);
            closes.push(item.close);
            volumes.push(item.volume);
            volColors.push(item.close >= item.open ? '#ef5350' : '#26a69a');
        }

        var ma5 = calculateMA(closes, 5);
        var ma10 = calculateMA(closes, 10);
        var ma20 = calculateMA(closes, 20);

        var mainSeries = [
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
                    borderColor0: '#26a69a',
                    borderWidth: 1,
                },
            },
            {
                name: 'MA5',
                type: 'line',
                data: ma5,
                smooth: true,
                symbol: 'none',
                lineStyle: { width: 1, color: '#f0c040' },
                xAxisIndex: 0,
                yAxisIndex: 0,
            },
            {
                name: 'MA10',
                type: 'line',
                data: ma10,
                smooth: true,
                symbol: 'none',
                lineStyle: { width: 1, color: '#5b9bd5' },
                xAxisIndex: 0,
                yAxisIndex: 0,
            },
            {
                name: 'MA20',
                type: 'line',
                data: ma20,
                smooth: true,
                symbol: 'none',
                lineStyle: { width: 1, color: '#c77dff' },
                xAxisIndex: 0,
                yAxisIndex: 0,
            },
        ];

        var subSeries = [];
        var subYAxisConfig = {};
        var gridConfig = {};
        var subXAxisConfig = {};
        var subTooltipConfig = {};

        if (currentIndicator === 'macd') {
            var macdData = calculateMACD(closes);
            subSeries = [
                {
                    name: 'MACD',
                    type: 'bar',
                    data: macdData.macd.map(function (v) {
                        return { value: v, itemStyle: { color: v >= 0 ? '#ef5350' : '#26a69a' } };
                    }),
                    xAxisIndex: 1,
                    yAxisIndex: 1,
                },
                {
                    name: 'DIF',
                    type: 'line',
                    data: macdData.dif,
                    symbol: 'none',
                    lineStyle: { width: 1, color: '#f0c040' },
                    xAxisIndex: 1,
                    yAxisIndex: 1,
                },
                {
                    name: 'DEA',
                    type: 'line',
                    data: macdData.dea,
                    symbol: 'none',
                    lineStyle: { width: 1, color: '#5b9bd5' },
                    xAxisIndex: 1,
                    yAxisIndex: 1,
                },
            ];
        } else if (currentIndicator === 'rsi') {
            var rsi6 = calculateRSI(closes, 6);
            var rsi12 = calculateRSI(closes, 12);
            subSeries = [
                {
                    name: 'RSI6',
                    type: 'line',
                    data: rsi6,
                    symbol: 'none',
                    lineStyle: { width: 1, color: '#f0c040' },
                    xAxisIndex: 1,
                    yAxisIndex: 1,
                },
                {
                    name: 'RSI12',
                    type: 'line',
                    data: rsi12,
                    symbol: 'none',
                    lineStyle: { width: 1, color: '#5b9bd5' },
                    xAxisIndex: 1,
                    yAxisIndex: 1,
                },
            ];
        } else {
            subSeries = [
                {
                    name: '成交量',
                    type: 'bar',
                    data: volumes.map(function (v, idx) {
                        return { value: v, itemStyle: { color: volColors[idx] } };
                    }),
                    xAxisIndex: 1,
                    yAxisIndex: 1,
                },
            ];
        }

        var gridConfig = [
            { left: '6%', right: '3%', top: '6%', height: '58%', containLabel: false },
            { left: '6%', right: '3%', top: '72%', height: '18%', containLabel: false },
        ];

        var subYAxisName = currentIndicator === 'macd' ? 'MACD' :
            currentIndicator === 'rsi' ? 'RSI' : '成交量';

        var option = {
            backgroundColor: '#fff',
            animation: false,
            tooltip: {
                trigger: 'axis',
                axisPointer: {
                    type: 'cross',
                    crossStyle: { color: '#999' },
                },
                backgroundColor: 'rgba(50,50,50,0.95)',
                borderColor: '#333',
                borderWidth: 1,
                textStyle: { color: '#fff', fontSize: 12 },
                formatter: function (params) {
                    if (!params || params.length === 0) return '';
                    var date = params[0].axisValue;
                    var html = '<div style="font-weight:600;margin-bottom:4px;">' + date + '</div>';
                    for (var i = 0; i < params.length; i++) {
                        var p = params[i];
                        if (p.seriesType === 'candlestick') {
                            var v = p.data;
                            var open = v[1], close = v[2], low = v[3], high = v[4];
                            var chg = ((close - open) / open * 100).toFixed(2);
                            var chgColor = close >= open ? '#ef5350' : '#26a69a';
                            html += '<div>开 <b>' + open.toFixed(2) + '</b>  收 <b style="color:' + chgColor + '">' + close.toFixed(2) + '</b></div>';
                            html += '<div>高 <b>' + high.toFixed(2) + '</b>  低 <b>' + low.toFixed(2) + '</b></div>';
                            html += '<div>幅 <b style="color:' + chgColor + '">' + chg + '%</b></div>';
                        } else if (p.seriesName.indexOf('MA') === 0) {
                            html += '<div style="color:' + p.color + '">' + p.seriesName + ': ' + (p.value != null ? p.value.toFixed(2) : '--') + '</div>';
                        } else if (p.seriesName === '成交量' || p.seriesName === 'MACD') {
                            var volVal = typeof p.value === 'object' ? p.value.value : p.value;
                            html += '<div style="color:' + p.color + '">' + p.seriesName + ': ' + (volVal != null ? volVal.toLocaleString() : '--') + '</div>';
                        } else {
                            html += '<div style="color:' + p.color + '">' + p.seriesName + ': ' + (p.value != null ? p.value : '--') + '</div>';
                        }
                    }
                    return html;
                },
            },
            legend: {
                data: ['MA5', 'MA10', 'MA20'],
                top: 0,
                left: 'center',
                icon: 'roundRect',
                itemWidth: 14,
                itemHeight: 3,
                textStyle: { fontSize: 11, color: '#999' },
            },
            axisPointer: {
                link: [{ xAxisIndex: 'all' }],
            },
            grid: gridConfig,
            xAxis: [
                {
                    type: 'category',
                    data: dates,
                    boundaryGap: false,
                    gridIndex: 0,
                    axisLine: { lineStyle: { color: '#ddd' } },
                    axisLabel: { show: false },
                    axisTick: { show: false },
                },
                {
                    type: 'category',
                    data: dates,
                    boundaryGap: false,
                    gridIndex: 1,
                    axisLine: { lineStyle: { color: '#ddd' } },
                    axisLabel: {
                        fontSize: 10,
                        color: '#999',
                        formatter: function (val) {
                            if (!val) return '';
                            if (val.length >= 16) return val.substring(5, 10) + ' ' + val.substring(11, 16);
                            return val.substring(5, 10);
                        },
                    },
                    axisTick: { show: false },
                },
            ],
            yAxis: [
                {
                    type: 'value',
                    gridIndex: 0,
                    scale: true,
                    splitNumber: 4,
                    axisLine: { show: false },
                    axisTick: { show: false },
                    splitLine: { lineStyle: { color: '#f5f5f5' } },
                    axisLabel: { fontSize: 10, color: '#999' },
                },
                {
                    type: 'value',
                    gridIndex: 1,
                    scale: true,
                    splitNumber: 2,
                    axisLine: { show: false },
                    axisTick: { show: false },
                    splitLine: { lineStyle: { color: '#f5f5f5' } },
                    axisLabel: {
                        fontSize: 10,
                        color: '#999',
                        formatter: function (val) {
                            if (currentIndicator === 'macd') return val.toFixed(2);
                            if (currentIndicator === 'rsi') return val.toFixed(0);
                            if (val >= 10000) return (val / 10000).toFixed(1) + '万';
                            return val;
                        },
                    },
                },
            ],
            dataZoom: [
                {
                    type: 'inside',
                    xAxisIndex: [0, 1],
                    start: 50,
                    end: 100,
                },
                {
                    type: 'slider',
                    xAxisIndex: [0, 1],
                    bottom: '2%',
                    height: 16,
                    start: 50,
                    end: 100,
                    borderColor: '#ddd',
                    fillerColor: 'rgba(64,158,255,0.15)',
                    handleStyle: { color: '#409EFF' },
                    textStyle: { fontSize: 10, color: '#999' },
                },
            ],
            series: mainSeries.concat(subSeries),
        };

        chart.setOption(option, true);

        if (!resizeHandler) {
            resizeHandler = function () {
                if (chart) chart.resize();
            };
            window.addEventListener('resize', resizeHandler);
        }
        chart.resize();
    }

    // ============================================================
    // 品种信息栏
    // ============================================================

    function updateInfoBar(data) {
        if (!data || data.length === 0) return;

        var last = data[data.length - 1];
        var prev = data.length > 1 ? data[data.length - 2] : last;

        document.getElementById('last-price').textContent = last.close.toFixed(2);
        document.getElementById('price-open').textContent = last.open.toFixed(2);
        document.getElementById('price-high').textContent = last.high.toFixed(2);
        document.getElementById('price-low').textContent = last.low.toFixed(2);
        document.getElementById('price-prev-close').textContent = prev.close.toFixed(2);

        var vol = last.volume;
        document.getElementById('price-volume').textContent = vol >= 10000 ? (vol / 10000).toFixed(1) + '万' : vol.toLocaleString();

        var chg = last.close - prev.close;
        var chgPct = prev.close !== 0 ? (chg / prev.close * 100) : 0;
        var sign = chg >= 0 ? '+' : '';
        var color = chg >= 0 ? '#ef5350' : '#26a69a';

        var elChg = document.getElementById('price-change');
        elChg.textContent = sign + chg.toFixed(2);
        elChg.style.color = color;

        var elChgPct = document.getElementById('price-change-pct');
        elChgPct.textContent = sign + chgPct.toFixed(2) + '%';
        elChgPct.style.color = color;

        var elLast = document.getElementById('last-price');
        elLast.style.color = color;

        var title = currentSymbol;
        if (window._klineSymbolName) title += ' ' + window._klineSymbolName;
        document.getElementById('kline-title').textContent = title;
    }

    // ============================================================
    // 搜索
    // ============================================================

    function searchSymbols(keyword) {
        if (!keyword || keyword.trim().length === 0) {
            hideSuggestions();
            return;
        }

        fetch('/api/v1/symbol/search?q=' + encodeURIComponent(keyword.trim()) + '&limit=12')
            .then(function (r) { return r.json(); })
            .then(function (resp) {
                var items = resp.items || [];
                showSuggestions(items);
            })
            .catch(function () { hideSuggestions(); });
    }

    function showSuggestions(items) {
        var container = document.getElementById('symbol-suggestions');
        if (!items || items.length === 0) {
            container.style.display = 'none';
            return;
        }

        var html = '';
        items.forEach(function (item) {
            var symbol = item.full_symbol || item.code || '';
            var name = item.name || '';
            var market = item.market || '';
            var marketLabel = { futures: '期货', stock: '股票', fund: '基金', index: '指数' }[market] || '';

            html += '<div class="suggestion-item" data-symbol="' + escapeHtml(symbol) + '">';
            html += '<div class="suggestion-main"><strong>' + escapeHtml(symbol) + '</strong> <span class="suggestion-name">' + escapeHtml(name) + '</span></div>';
            html += '<div class="suggestion-tag">' + marketLabel + '</div>';
            html += '</div>';
        });

        container.innerHTML = html;
        container.style.display = 'block';

        container.querySelectorAll('.suggestion-item').forEach(function (el) {
            el.addEventListener('mousedown', function (e) {
                e.preventDefault();
                selectSymbol(this.getAttribute('data-symbol'));
            });
        });
    }

    function hideSuggestions() {
        var container = document.getElementById('symbol-suggestions');
        if (container) container.style.display = 'none';
    }

    function selectSymbol(symbol) {
        document.getElementById('symbol-input').value = symbol;
        currentSymbol = symbol;
        hideSuggestions();
        loadKlineData();
        if (history.pushState) {
            history.pushState(null, '', '/admin/kline/' + encodeURIComponent(symbol) + '/');
        }
    }

    // ============================================================
    // 全屏
    // ============================================================

    function toggleFullscreen() {
        var el = document.getElementById('kline-chart');
        if (!document.fullscreenElement) {
            (el.requestFullscreen || el.webkitRequestFullscreen || el.mozRequestFullScreen || el.msRequestFullscreen).call(el);
        } else {
            (document.exitFullscreen || document.webkitExitFullscreen || document.mozCancelFullScreen || document.msExitFullscreen).call(document);
        }
        setTimeout(function () { if (chart) chart.resize(); }, 300);
    }

    // ============================================================
    // 初始化
    // ============================================================

    function init() {
        currentSymbol = document.getElementById('symbol-input').value || '';
        loadKlineData();

        var symbolInput = document.getElementById('symbol-input');
        symbolInput.addEventListener('input', function () {
            if (searchTimer) clearTimeout(searchTimer);
            var keyword = this.value;
            searchTimer = setTimeout(function () { searchSymbols(keyword); }, 200);
        });

        symbolInput.addEventListener('focus', function () {
            if (this.value.trim().length > 0) searchSymbols(this.value);
        });

        symbolInput.addEventListener('keydown', function (e) {
            if (e.key === 'Enter') {
                if (searchTimer) clearTimeout(searchTimer);
                hideSuggestions();
                loadKlineData();
                if (history.pushState) {
                    history.pushState(null, '', '/admin/kline/' + encodeURIComponent(this.value) + '/');
                }
            }
            if (e.key === 'Escape') {
                hideSuggestions();
            }
        });

        document.addEventListener('click', function (e) {
            var input = document.getElementById('symbol-input');
            var suggestions = document.getElementById('symbol-suggestions');
            if (e.target !== input && suggestions && !suggestions.contains(e.target)) {
                hideSuggestions();
            }
        });

        document.querySelectorAll('.period-btn').forEach(function (btn) {
            btn.addEventListener('click', function () {
                document.querySelectorAll('.period-btn').forEach(function (b) { b.classList.remove('active'); });
                this.classList.add('active');
                loadKlineData();
            });
        });

        document.querySelectorAll('.indicator-btn').forEach(function (btn) {
            btn.addEventListener('click', function () {
                document.querySelectorAll('.indicator-btn').forEach(function (b) { b.classList.remove('active'); });
                this.classList.add('active');
                currentIndicator = this.dataset.indicator || 'volume';
                loadKlineData();
            });
        });

        var refreshBtn = document.getElementById('refresh-btn');
        if (refreshBtn) refreshBtn.addEventListener('click', loadKlineData);

        var fullscreenBtn = document.getElementById('fullscreen-btn');
        if (fullscreenBtn) fullscreenBtn.addEventListener('click', toggleFullscreen);

        document.addEventListener('keydown', function (e) {
            if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;
            if (e.key === 'r' || e.key === 'R') loadKlineData();
            if (e.key === 'f' || e.key === 'F') toggleFullscreen();
            if (e.key === 'Escape') hideSuggestions();
        });
    }

    window.KlineApp = { load: loadKlineData };

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

})();
