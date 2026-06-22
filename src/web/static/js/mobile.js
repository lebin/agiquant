// File: src/web/static/js/mobile.js

/**
 * 移动端适配脚本
 * 自动检测移动设备并调整UI
 */
document.addEventListener('DOMContentLoaded', function() {
    const isMobile = window.innerWidth <= 768;

    if (isMobile) {
        // 表格响应式包装
        document.querySelectorAll('.table').forEach(table => {
            const wrapper = document.createElement('div');
            wrapper.className = 'table-responsive';
            table.parentNode.insertBefore(wrapper, table);
            wrapper.appendChild(table);
        });

        // 按钮适配
        document.querySelectorAll('.btn').forEach(btn => {
            btn.style.padding = '10px 15px';
            btn.style.minHeight = '44px';
        });

        // 卡片适配
        document.querySelectorAll('.card').forEach(card => {
            card.style.marginBottom = '15px';
        });
    }
});

/**
 * 窗口大小变化时重新适配
 */
let resizeTimer;
window.addEventListener('resize', function() {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function() {
        const isMobile = window.innerWidth <= 768;
        document.querySelectorAll('.btn').forEach(btn => {
            if (isMobile) {
                btn.style.padding = '10px 15px';
                btn.style.minHeight = '44px';
            } else {
                btn.style.padding = '';
                btn.style.minHeight = '';
            }
        });
    }, 250);
});