// File: src/web/static/js/mobile.js
document.addEventListener('DOMContentLoaded', function() {
    const isMobile = window.innerWidth <= 768;
    if (isMobile) {
        document.querySelectorAll('.table').forEach(table => {
            const wrapper = document.createElement('div');
            wrapper.className = 'table-responsive';
            table.parentNode.insertBefore(wrapper, table);
            wrapper.appendChild(table);
        });
        document.querySelectorAll('.btn').forEach(btn => {
            btn.style.padding = '10px 15px';
            btn.style.minHeight = '44px';
        });
    }
});