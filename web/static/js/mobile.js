// web/static/js/mobile.js
// 移动端交互增强

document.addEventListener('DOMContentLoaded', function() {
    // 检测是否为移动端
    const isMobile = window.innerWidth <= 768;
    
    if (isMobile) {
        // 为表格添加横向滚动
        document.querySelectorAll('.table').forEach(table => {
            const wrapper = document.createElement('div');
            wrapper.className = 'table-responsive';
            table.parentNode.insertBefore(wrapper, table);
            wrapper.appendChild(table);
        });
        
        // 增大按钮点击区域
        document.querySelectorAll('.btn').forEach(btn => {
            btn.style.padding = '10px 15px';
            btn.style.minHeight = '44px';
        });
    }
});

// 触摸滑动刷新
let touchStartX = 0;
let touchEndX = 0;

document.addEventListener('touchstart', function(e) {
    touchStartX = e.changedTouches[0].screenX;
});

document.addEventListener('touchend', function(e) {
    touchEndX = e.changedTouches[0].screenX;
    const diff = touchStartX - touchEndX;
    if (Math.abs(diff) > 50) {
        // 滑动翻页或刷新
        console.log('滑动检测:', diff > 0 ? '左滑' : '右滑');
    }
});