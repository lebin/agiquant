// File: src/web/static/js/charts.js

/**
 * 创建权益曲线图表
 * @param {string} containerId - 容器元素ID
 * @param {string[]} dates - 日期数组
 * @param {number[]} values - 权益值数组
 */
function createEquityChart(containerId, dates, values) {
    if (!dates || !values || dates.length === 0) return;

    const trace = {
        x: dates,
        y: values,
        type: 'scatter',
        mode: 'lines',
        name: '权益',
        line: { color: '#1f77b4', width: 2 }
    };

    const layout = {
        title: '权益曲线',
        yaxis: { title: '权益 (¥)' },
        hovermode: 'x unified',
        margin: { t: 30, l: 50, r: 30, b: 40 }
    };

    Plotly.newPlot(containerId, [trace], layout);
}

/**
 * 创建柱状图
 * @param {string} containerId - 容器元素ID
 * @param {string[]} labels - 标签数组
 * @param {number[]} values - 数值数组
 * @param {string} title - 图表标题
 * @param {string} yTitle - Y轴标题
 */
function createBarChart(containerId, labels, values, title, yTitle) {
    if (!labels || !values || labels.length === 0) return;

    const trace = {
        x: labels,
        y: values,
        type: 'bar',
        name: title
    };

    const layout = {
        title: title,
        yaxis: { title: yTitle || '值' },
        margin: { t: 30, l: 50, r: 30, b: 40 }
    };

    Plotly.newPlot(containerId, [trace], layout);
}

/**
 * 创建收益分布图
 * @param {string} containerId - 容器元素ID
 * @param {number[]} values - 收益率数组
 */
function createDistributionChart(containerId, values) {
    if (!values || values.length === 0) return;

    const trace = {
        x: values,
        type: 'histogram',
        name: '收益分布',
        nbinsx: 30,
        marker: { color: '#1f77b4' }
    };

    const layout = {
        title: '收益分布',
        xaxis: { title: '收益率' },
        yaxis: { title: '频次' },
        margin: { t: 30, l: 50, r: 30, b: 40 }
    };

    Plotly.newPlot(containerId, [trace], layout);
}