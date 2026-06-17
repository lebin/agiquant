// web/static/js/charts.js
// 通用图表函数

function createEquityChart(containerId, dates, values) {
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

function createDrawdownChart(containerId, dates, values) {
    const trace = {
        x: dates,
        y: values,
        type: 'scatter',
        mode: 'lines',
        name: '回撤',
        line: { color: '#d62728', width: 2 }
    };
    
    const layout = {
        title: '回撤曲线',
        yaxis: { title: '回撤 (%)' },
        hovermode: 'x unified',
        margin: { t: 30, l: 50, r: 30, b: 40 }
    };
    
    Plotly.newPlot(containerId, [trace], layout);
}

function createBarChart(containerId, labels, values, title, yTitle) {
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