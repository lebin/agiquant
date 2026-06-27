/* File: src/admin/static/js/market.js */

/**
 * AgiQuant 行情中心交互脚本
 *
 * 功能：
 * 1. 品种搜索（防抖300ms）
 * 2. 交易所Tab切换
 * 3. 行情列表渲染（涨跌着色、排序）
 * 4. 批量实时行情刷新
 * 5. 自选股管理（localStorage）
 * 6. 分页
 * 7. CSV导出
 * 8. 键盘快捷键
 */

(function () {
    'use strict';

    // ============================================================
    // 全局状态
    // ============================================================
    var state = {
        currentExchange: '',
        currentKeyword: '',
        currentPage: 1,
        pageSize: 50,
        totalPages: 0,
        totalCount: 0,
        symbols: [],
        sortField: '',
        sortAsc: true,
        starSymbols: [],
        searchTimer: null,
        refreshTimer: null,
        isLoading: false,
    };

    try {
        state.starSymbols = JSON.parse(localStorage.getItem('agiquant_stars') || '[]');
    } catch (e) {
        state.starSymbols = [];
    }

    function saveStars() {
        localStorage.setItem('agiquant_stars', JSON.stringify(state.starSymbols));
    }

    function isStarred(symbol) {
        return state.starSymbols.indexOf(symbol) !== -1;
    }

    function toggleStar(symbol, e) {
        if (e) e.stopPropagation();
        var idx = state.starSymbols.indexOf(symbol);
        if (idx !== -1) {
            state.starSymbols.splice(idx, 1);
        } else {
            state.starSymbols.push(symbol);
        }
        saveStars();
        renderTable();
        updateStats();
    }

    // ============================================================
    // 工具函数
    // ============================================================

    function escapeHtml(str) {
        if (!str) return '';
        return String(str).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }

    function formatNumber(num, decimals) {
        var n = parseFloat(num);
        if (isNaN(n)) return '--';
        return n.toLocaleString('zh-CN', { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
    }

    function formatVolume(num) {
        var n = parseInt(num);
        if (isNaN(n)) return '--';
        if (n >= 100000000) return (n / 100000000).toFixed(1) + '亿';
        if (n >= 10000) return (n / 10000).toFixed(1) + '万';
        return n.toLocaleString('zh-CN');
    }

    // ============================================================
    // 数据加载
    // ============================================================

    function showLoading() {
        state.isLoading = true;
        var tbody = document.getElementById('market-tbody');
        var html = '';
        for (var i = 0; i < 10; i++) {
            html += '<tr class="skeleton-row">';
            html += '<td><div class="skeleton-box" style="width:18px;height:18px;border-radius:50%;"></div></td>';
            html += '<td><div class="skeleton-box" style="width:80px;"></div></td>';
            html += '<td><div class="skeleton-box" style="width:60px;"></div></td>';
            html += '<td><div class="skeleton-box" style="width:40px;"></div></td>';
            html += '<td><div class="skeleton-box" style="width:70px;"></div></td>';
            html += '<td><div class="skeleton-box" style="width:60px;"></div></td>';
            html += '<td><div class="skeleton-box" style="width:55px;"></div></td>';
            html += '<td><div class="skeleton-box" style="width:50px;"></div></td>';
            html += '<td><div class="skeleton-box" style="width:50px;"></div></td>';
            html += '<td><div class="skeleton-box" style="width:60px;"></div></td>';
            html += '</tr>';
        }
        tbody.innerHTML = html;
    }

    function hideLoading() {
        state.isLoading = false;
    }

    function showError(msg) {
        state.isLoading = false;
        var tbody = document.getElementById('market-tbody');
        tbody.innerHTML = '<tr><td colspan="10" class="empty-state"><div class="empty-icon">📭</div><div>' + msg + '</div></td></tr>';
    }

    function showEmpty() {
        var msg = '暂无数据';
        if (state.currentExchange === '' && state.starSymbols.length === 0) {
            msg = '暂无自选股，请在其他Tab中点击 ☆ 添加';
        } else if (state.currentKeyword) {
            msg = '未找到匹配 "' + escapeHtml(state.currentKeyword) + '" 的品种';
        }
        var tbody = document.getElementById('market-tbody');
        tbody.innerHTML = '<tr><td colspan="10" class="empty-state"><div class="empty-icon">📭</div><div>' + msg + '</div></td></tr>';
    }

    function loadMarketData(page, keyword, exchange) {
        state.currentPage = page || 1;
        state.currentKeyword = keyword || '';
        state.currentExchange = exchange || '';

        if (state.currentExchange === '') {
            loadStarData();
            return;
        }

        var url = '/admin/api/market/data/?page=' + state.currentPage + '&page_size=' + state.pageSize;
        if (state.currentKeyword) url += '&keyword=' + encodeURIComponent(state.currentKeyword);
        if (state.currentExchange) url += '&exchange=' + encodeURIComponent(state.currentExchange);

        showLoading();

        fetch(url)
            .then(function (r) { return r.json(); })
            .then(function (resp) {
                var data = resp.data || resp;
                var items = data.items || [];
                var total = data.total || 0;

                state.symbols = items;
                state.totalCount = total;
                state.totalPages = Math.ceil(total / state.pageSize) || 1;

                hideLoading();
                renderTable();
                renderPagination();
                updateStats();

                if (items.length > 0) {
                    fetchBatchQuotes(items);
                } else {
                    showEmpty();
                }
            })
            .catch(function (err) {
                console.error('行情加载失败:', err);
                showError('⚠️ 加载失败，请检查网络连接');
            });
    }

    function loadStarData() {
        if (state.starSymbols.length === 0) {
            loadDefaultIndices();
            return;
        }

        var symbolsToSend = state.starSymbols.slice(0, 100);
        showLoading();

        fetch('/admin/api/market/batch-tick/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ symbols: symbolsToSend })
        })
            .then(function (r) { return r.json(); })
            .then(function (resp) {
                var quotes = resp.data || {};
                var items = [];
                for (var sym in quotes) {
                    if (quotes.hasOwnProperty(sym)) {
                        var q = quotes[sym];
                        items.push({
                            symbol: sym,
                            name: '',
                            exchange: '',
                            market: '',
                            _realtime: q,
                        });
                    }
                }

                state.symbols = items;
                state.totalCount = items.length;
                state.totalPages = 1;

                hideLoading();
                renderTable();
                renderPagination();
                updateStats();
            })
            .catch(function (err) {
                console.error('自选加载失败:', err);
                showError('⚠️ 加载自选失败');
            });
    }

    function loadDefaultIndices() {
        showLoading();
        fetch('/admin/api/market/indices/')
            .then(function (r) { return r.json(); })
            .then(function (resp) {
                var data = resp.data || resp;
                var items = data.items || [];
                state.symbols = items;
                state.totalCount = items.length;
                state.totalPages = 1;
                hideLoading();
                renderTable();
                renderPagination();
                updateStats();
            })
            .catch(function (err) {
                console.error('加载指数失败:', err);
                showError('⚠️ 加载指数失败');
            });
    }

    // ============================================================
    // 批量行情
    // ============================================================

    function fetchBatchQuotes(items) {
        if (!items || items.length === 0) return;

        var symbols = items.map(function (item) {
            return item.symbol || item.full_symbol || '';
        }).filter(function (s) { return s.length > 0; });

        if (symbols.length === 0) return;

        fetch('/admin/api/market/batch-tick/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ symbols: symbols })
        })
            .then(function (r) { return r.json(); })
            .then(function (resp) {
                var quotes = resp.data || {};
                items.forEach(function (item) {
                    var sym = item.symbol || item.full_symbol || '';
                    if (quotes[sym]) {
                        item._realtime = quotes[sym];
                        if (!item.name && quotes[sym].instrument_name) {
                            item.name = quotes[sym].instrument_name;
                        }
                    }
                });
                renderTable();
                updateStats();
            })
            .catch(function () { });
    }

    // ============================================================
    // 排序
    // ============================================================

    function sortBy(field) {
        if (state.sortField === field) {
            state.sortAsc = !state.sortAsc;
        } else {
            state.sortField = field;
            state.sortAsc = false;
        }
        sortSymbols();
        renderTable();
        renderSortIndicators();
    }

    function sortSymbols() {
        var field = state.sortField;
        var asc = state.sortAsc;
        if (!field) return;

        state.symbols.sort(function (a, b) {
            var va = getSortValue(a, field);
            var vb = getSortValue(b, field);
            if (typeof va === 'number' && typeof vb === 'number') {
                return asc ? va - vb : vb - va;
            }
            va = String(va);
            vb = String(vb);
            return asc ? va.localeCompare(vb) : vb.localeCompare(va);
        });
    }

    function getSortValue(item, field) {
        var rt = item._realtime || {};
        switch (field) {
            case 'symbol': return item.symbol || '';
            case 'name': return item.name || '';
            case 'price': return parseFloat(rt.price) || 0;
            case 'change': return parseFloat(rt.change) || 0;
            case 'change_pct': return parseFloat(rt.change_pct) || 0;
            case 'volume': return parseInt(rt.volume) || 0;
            case 'open_interest': return parseInt(rt.open_interest) || 0;
            default: return '';
        }
    }

    function renderSortIndicators() {
        document.querySelectorAll('.market-table th[data-sort]').forEach(function (th) {
            var field = th.getAttribute('data-sort');
            var indicator = th.querySelector('.sort-indicator');
            if (!indicator) {
                indicator = document.createElement('span');
                indicator.className = 'sort-indicator';
                th.appendChild(indicator);
            }
            if (field === state.sortField) {
                indicator.textContent = state.sortAsc ? ' ▲' : ' ▼';
                indicator.className = 'sort-indicator active';
            } else {
                indicator.textContent = '';
                indicator.className = 'sort-indicator';
            }
        });
    }

    // ============================================================
    // 渲染
    // ============================================================

    function renderTable() {
        var items = state.symbols;
        var tbody = document.getElementById('market-tbody');

        if (!items || items.length === 0) {
            showEmpty();
            return;
        }

        var html = '';
        items.forEach(function (item) {
            var rt = item._realtime || {};
            var symbol = item.symbol || '-';
            var name = item.name || rt.instrument_name || '-';
            var exchange = item.exchange || '-';
            var lastPrice = rt.price;
            var prevClose = rt.prev_close || 0;
            var change = parseFloat(rt.change) || 0;
            var changePct = parseFloat(rt.change_pct) || 0;
            var volume = rt.volume;
            var openInterest = rt.open_interest || item.open_interest;

            var isUp = change > 0;
            var isDown = change < 0;
            var priceClass = isUp ? 'price-up' : (isDown ? 'price-down' : 'price-flat');
            var sign = change > 0 ? '+' : '';

            var priceDisplay = lastPrice != null ? formatNumber(lastPrice, 2) : '--';
            var volDisplay = volume != null ? formatVolume(volume) : '--';
            var oiDisplay = openInterest != null ? formatVolume(openInterest) : '--';

            var starred = isStarred(symbol);

            html += '<tr class="clickable ' + priceClass + '-row" onclick="window.MarketApp.goToKline(\'' + escapeHtml(symbol) + '\')">';
            html += '<td><span class="star-btn ' + (starred ? '' : 'inactive') + '" onclick="window.MarketApp.toggleStar(\'' + escapeHtml(symbol) + '\', event)">' + (starred ? '★' : '☆') + '</span></td>';
            html += '<td><span class="symbol-code">' + escapeHtml(symbol) + '</span></td>';
            html += '<td>' + escapeHtml(name) + '</td>';
            html += '<td><span class="exchange-tag">' + escapeHtml(exchange) + '</span></td>';
            html += '<td class="price-cell ' + priceClass + '">' + priceDisplay + '</td>';
            html += '<td class="' + priceClass + '">' + sign + change.toFixed(2) + '</td>';
            html += '<td class="' + priceClass + '"><span class="change-badge ' + (isUp ? 'badge-up' : (isDown ? 'badge-down' : 'badge-flat')) + '">' + sign + changePct.toFixed(2) + '%</span></td>';
            html += '<td class="volume-cell">' + volDisplay + '</td>';
            html += '<td>' + oiDisplay + '</td>';
            html += '<td><a href="/admin/kline/' + encodeURIComponent(symbol) + '/" onclick="event.stopPropagation()" class="kline-link">K线</a></td>';
            html += '</tr>';
        });

        tbody.innerHTML = html;
    }

    function updateStats() {
        var items = state.symbols;
        var total = state.totalCount;

        var up = 0, down = 0, flat = 0;
        items.forEach(function (item) {
            var rt = item._realtime || {};
            var changePct = parseFloat(rt.change_pct);
            if (isNaN(changePct)) {
                flat++;
            } else if (changePct > 0) {
                up++;
            } else if (changePct < 0) {
                down++;
            } else {
                flat++;
            }
        });

        var elTotal = document.getElementById('stat-total');
        var elUp = document.getElementById('stat-up');
        var elDown = document.getElementById('stat-down');
        var elFlat = document.getElementById('stat-flat');

        if (elTotal) elTotal.textContent = total;
        if (elUp) elUp.textContent = up;
        if (elDown) elDown.textContent = down;
        if (elFlat) elFlat.textContent = flat;
    }

    function renderPagination() {
        var container = document.getElementById('pagination');
        var totalPages = state.totalPages;
        var currentPage = state.currentPage;

        if (totalPages <= 1) {
            container.innerHTML = '<span class="page-info">共 ' + state.totalCount + ' 条</span>';
            return;
        }

        var html = '';
        html += '<span class="page-info">共 ' + state.totalCount + ' 条</span>';

        html += '<button class="page-btn" ' + (currentPage <= 1 ? 'disabled' : '') + ' onclick="window.MarketApp.goToPage(' + (currentPage - 1) + ')">‹</button>';

        var startPage = Math.max(1, currentPage - 2);
        var endPage = Math.min(totalPages, currentPage + 2);

        if (startPage > 1) {
            html += '<button class="page-btn" onclick="window.MarketApp.goToPage(1)">1</button>';
            if (startPage > 2) html += '<span class="page-ellipsis">…</span>';
        }

        for (var p = startPage; p <= endPage; p++) {
            html += '<button class="page-btn ' + (p === currentPage ? 'active' : '') + '" onclick="window.MarketApp.goToPage(' + p + ')">' + p + '</button>';
        }

        if (endPage < totalPages) {
            if (endPage < totalPages - 1) html += '<span class="page-ellipsis">…</span>';
            html += '<button class="page-btn" onclick="window.MarketApp.goToPage(' + totalPages + ')">' + totalPages + '</button>';
        }

        html += '<button class="page-btn" ' + (currentPage >= totalPages ? 'disabled' : '') + ' onclick="window.MarketApp.goToPage(' + (currentPage + 1) + ')">›</button>';

        html += '<select class="page-size-select" onchange="window.MarketApp.changePageSize(this.value)">';
        [20, 50, 100].forEach(function (size) {
            html += '<option value="' + size + '"' + (size === state.pageSize ? ' selected' : '') + '>' + size + '条/页</option>';
        });
        html += '</select>';

        container.innerHTML = html;
    }

    // ============================================================
    // 导出
    // ============================================================

    function exportCSV() {
        var symbols = state.symbols.map(function (item) {
            return item.symbol || '';
        }).filter(function (s) { return s.length > 0; });
        if (symbols.length === 0) {
            alert('没有可导出的数据');
            return;
        }
        window.location.href = '/admin/api/market/export/?symbols=' + encodeURIComponent(symbols.join(','));
    }

    // ============================================================
    // 导航
    // ============================================================

    function goToKline(symbol) {
        window.location.href = '/admin/kline/' + encodeURIComponent(symbol) + '/';
    }

    function goToPage(page) {
        state.currentPage = page;
        loadMarketData(page, state.currentKeyword, state.currentExchange);
    }

    function changePageSize(size) {
        state.pageSize = parseInt(size) || 50;
        state.currentPage = 1;
        loadMarketData(1, state.currentKeyword, state.currentExchange);
    }

    // ============================================================
    // 初始化
    // ============================================================

    function init() {
        loadMarketData(1);

        var searchInput = document.getElementById('search-input');
        var searchBtn = document.getElementById('search-btn');
        var refreshBtn = document.getElementById('refresh-btn');
        var exportBtn = document.getElementById('export-btn');

        if (searchBtn) {
            searchBtn.addEventListener('click', function () {
                var keyword = searchInput.value;
                state.currentKeyword = keyword;
                loadMarketData(1, keyword, state.currentExchange);
            });
        }

        if (searchInput) {
            searchInput.addEventListener('input', function () {
                var keyword = this.value;
                if (state.searchTimer) clearTimeout(state.searchTimer);
                state.searchTimer = setTimeout(function () {
                    state.currentKeyword = keyword;
                    loadMarketData(1, keyword, state.currentExchange);
                }, 300);
            });

            searchInput.addEventListener('keydown', function (e) {
                if (e.key === 'Enter') {
                    if (state.searchTimer) clearTimeout(state.searchTimer);
                    state.currentKeyword = this.value;
                    loadMarketData(1, this.value, state.currentExchange);
                }
                if (e.key === 'Escape') {
                    this.value = '';
                    state.currentKeyword = '';
                    loadMarketData(1, '', state.currentExchange);
                }
            });
        }

        if (refreshBtn) {
            refreshBtn.addEventListener('click', function () {
                var btn = this;
                btn.innerHTML = '<span class="btn-icon spinning">↻</span> 刷新中';
                btn.disabled = true;
                loadMarketData(state.currentPage, state.currentKeyword, state.currentExchange);
                setTimeout(function () {
                    btn.innerHTML = '<span class="btn-icon">↻</span> 刷新';
                    btn.disabled = false;
                }, 1500);
            });
        }

        if (exportBtn) {
            exportBtn.addEventListener('click', exportCSV);
        }

        document.querySelectorAll('.market-tab').forEach(function (tab) {
            tab.addEventListener('click', function () {
                document.querySelectorAll('.market-tab').forEach(function (t) { t.classList.remove('active'); });
                this.classList.add('active');
                var exchange = this.getAttribute('data-exchange');
                state.currentExchange = exchange;
                state.currentPage = 1;
                state.currentKeyword = '';
                if (searchInput) searchInput.value = '';
                loadMarketData(1, '', exchange);
            });
        });

        document.querySelectorAll('.market-table th[data-sort]').forEach(function (th) {
            th.addEventListener('click', function () {
                sortBy(this.getAttribute('data-sort'));
            });
        });

        document.addEventListener('keydown', function (e) {
            if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA' || e.target.tagName === 'SELECT') return;
            if (e.key === 'r' || e.key === 'R') {
                loadMarketData(state.currentPage, state.currentKeyword, state.currentExchange);
            }
            if (e.key === 'e' || e.key === 'E') {
                exportCSV();
            }
        });

        state.refreshTimer = setInterval(function () {
            if (state.symbols.length > 0 && !state.isLoading) {
                if (state.currentExchange === '') {
                    loadStarData();
                } else {
                    fetchBatchQuotes(state.symbols);
                }
                var statusEl = document.getElementById('refresh-status');
                if (statusEl) {
                    statusEl.textContent = '已更新 ' + new Date().toLocaleTimeString('zh-CN');
                    setTimeout(function () { statusEl.textContent = ''; }, 5000);
                }
            }
        }, 15000);
    }

    // ============================================================
    // 公开 API
    // ============================================================

    window.MarketApp = {
        goToKline: goToKline,
        goToPage: goToPage,
        changePageSize: changePageSize,
        toggleStar: toggleStar,
        exportCSV: exportCSV,
        refresh: function () {
            loadMarketData(state.currentPage, state.currentKeyword, state.currentExchange);
        }
    };

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

})();
