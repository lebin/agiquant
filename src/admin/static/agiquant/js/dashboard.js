/* File: src/admin/static/agiquant/js/dashboard.js */

/**
 * AgiQuant Admin 仪表盘交互脚本
 * 
 * 功能：
 * 1. 加载统计数据并更新统计卡片
 * 2. 渲染收益曲线图（ECharts）
 * 3. 渲染资产配置饼图（ECharts）
 * 4. 定时刷新数据
 */

(function() {
    'use strict';

    // ============================================================
    // 统计卡片更新
    // ============================================================

    /**
     * 加载仪表盘统计数据
     */
    function loadDashboardStats() {
        fetch('/admin/api/dashboard/stats/')
            .then(function(response) { return response.json(); })
            .then(function(data) {
                if (data.code === 0 && data.data) {
                    updateStatCards(data.data);
                }
            })
            .catch(function(error) {
                console.warn('加载统计数据失败:', error);
            });
    }

    /**
     * 更新统计卡片
     * @param {Object} stats - 统计数据
     */
    function updateStatCards(stats) {
        var mapping = {
            'total_strategies': 'stat-total_strategies',
            'running_strategies': 'stat-running_strategies',
            'today_signals': 'stat-today_signals',
            'positions_count': 'stat-positions_count'
        };

        for (var key in mapping) {
            var el = document.getElementById(mapping[key]);
            if (el && stats[key] !== undefined) {
                el.textContent = stats[key];
            }
        }
    }

    // ============================================================
    // 收益曲线图表
    // ============================================================

    var returnsChart = null;

    /**
     * 加载收益曲线数据并渲染
     */
    function loadReturnsChart() {
        fetch('/admin/api/dashboard/returns/?days=30')
            .then(function(response) { return response.json(); })
            .then(function(data) {
                if (data.code === 0 && data.data) {
                    renderReturnsChart(data.data);
                }
            })
            .catch(function(error) {
                console.warn('加载收益曲线失败:', error);
            });
    }

    /**
     * 渲染收益曲线图
     * @param {Object} data - 图表数据 {dates: [], values: []}
     */
    function renderReturnsChart(data) {
        var dom = document.getElementById('returns-chart');
        if (!dom) return;

        if (!returnsChart) {
            returnsChart = echarts.init(dom);
        }

        var option = {
            tooltip: {
                trigger: 'axis',
                formatter: function(params) {
                    var result = params[0].axisValue + '<br/>';
                    for (var i = 0; i < params.length; i++) {
                        result += params[i].seriesName + ': ¥' + params[i].value.toFixed(2) + '<br/>';
                    }
                    return result;
                }
            },
            legend: {
                data: ['组合收益', '基准'],
                bottom: 0,
                icon: 'circle',
                itemWidth: 8,
                itemHeight: 8
            },
            grid: {
                left: '3%',
                right: '4%',
                bottom: '15%',
                top: '5%',
                containLabel: true
            },
            xAxis: {
                type: 'category',
                data: data.dates || [],
                boundaryGap: false
            },
            yAxis: {
                type: 'value',
                axisLabel: {
                    formatter: '¥{value}'
                }
            },
            series: [
                {
                    name: '组合收益',
                    type: 'line',
                    smooth: true,
                    data: data.values || [],
                    lineStyle: {
                        color: '#409EFF',
                        width: 2
                    },
                    areaStyle: {
                        color: 'rgba(64, 158, 255, 0.10)'
                    }
                },
                {
                    name: '基准',
                    type: 'line',
                    smooth: true,
                    data: data.benchmark || [],
                    lineStyle: {
                        color: '#909399',
                        width: 1,
                        type: 'dashed'
                    }
                }
            ]
        };

        returnsChart.setOption(option);
        returnsChart.resize();

        // 窗口自适应
        window.addEventListener('resize', function() {
            if (returnsChart) returnsChart.resize();
        });
    }

    // ============================================================
    // 资产配置图表
    // ============================================================

    var allocationChart = null;

    /**
     * 加载资产配置数据并渲染
     */
    function loadAllocationChart() {
        fetch('/admin/api/dashboard/allocation/')
            .then(function(response) { return response.json(); })
            .then(function(data) {
                if (data.code === 0 && data.data) {
                    renderAllocationChart(data.data);
                }
            })
            .catch(function(error) {
                console.warn('加载资产配置失败:', error);
            });
    }

    /**
     * 渲染资产配置饼图
     * @param {Array} data - 图表数据 [{name: '', value: 0}]
     */
    function renderAllocationChart(data) {
        var dom = document.getElementById('allocation-chart');
        if (!dom) return;

        if (!allocationChart) {
            allocationChart = echarts.init(dom);
        }

        var colors = ['#409EFF', '#67c23a', '#e6a23c', '#f56c6c', '#909399'];
        var pieData = data.map(function(item, index) {
            return {
                name: item.name,
                value: item.value,
                itemStyle: {
                    color: colors[index % colors.length]
                }
            };
        });

        var option = {
            tooltip: {
                trigger: 'item',
                formatter: function(params) {
                    return params.name + '<br/>' +
                           '占比: ' + params.percent + '%<br/>' +
                           '金额: ¥' + (params.value * 10000).toFixed(0);
                }
            },
            legend: {
                orient: 'vertical',
                right: 20,
                top: 'center',
                icon: 'circle',
                itemWidth: 10,
                itemHeight: 10
            },
            series: [{
                type: 'pie',
                radius: ['45%', '72%'],
                avoidLabelOverlap: false,
                itemStyle: {
                    borderRadius: 4,
                    borderColor: '#fff',
                    borderWidth: 2
                },
                label: {
                    formatter: '{b}\n{d}%',
                    fontSize: 12,
                    color: '#606266'
                },
                data: pieData
            }]
        };

        allocationChart.setOption(option);
        allocationChart.resize();

        window.addEventListener('resize', function() {
            if (allocationChart) allocationChart.resize();
        });
    }

    // ============================================================
    // 初始化
    // ============================================================

    /**
     * 初始化仪表盘
     */
    function initDashboard() {
        loadDashboardStats();
        loadReturnsChart();
        loadAllocationChart();

        // 定时刷新（30秒）
        setInterval(function() {
            loadDashboardStats();
        }, 30000);
    }

    // DOM 加载完成后初始化
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initDashboard);
    } else {
        initDashboard();
    }

})();