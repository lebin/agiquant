#!/usr/bin/env python3
"""
AgiQuant E2E 测试入口 (pytest 集成)
使用 pytest-playwright 插件运行所有 E2E 浏览器自动化测试

运行方式:
  # 运行所有E2E测试（需要前后端服务运行）
  pytest test/test_e2e_all.py -v -m e2e

  # 运行冒烟测试
  pytest test/test_e2e_all.py -v -m smoke

  # 运行特定模块
  pytest test/test_e2e_all.py -v -k "TestDashboardAuth"

  # 运行单个测试
  pytest test/test_e2e_all.py::TestMarketKline::test_market_center_basic -v

注意事项:
  1. 需要先启动前后端服务（后端:8000, 前端:5173）
  2. K线测试依赖本地 data/code/d/ 下的真实历史数据
  3. 部分测试依赖外部行情数据源连接
"""

import asyncio
import sys
import jwt
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

# 确保项目路径在 sys.path 中
sys.path.insert(0, str(Path(__file__).parent.parent))

# ============================================================
# 全局配置
# ============================================================
BASE_URL = "http://localhost:5173"
API_URL = "http://localhost:8000"
JWT_SECRET = "agiquant-jwt-secret-2026"
JWT_ALGORITHM = "HS256"
DATA_DIR = Path(__file__).parent.parent / "data" / "code" / "d"


def gen_token(username="admin", user_id=1, role="admin", is_staff=True, is_superuser=True):
    """生成JWT测试Token"""
    now = datetime.now(timezone.utc)
    payload = {
        "user_id": user_id, "username": username, "role": role,
        "is_staff": is_staff, "is_superuser": is_superuser,
        "exp": now + timedelta(days=30), "iat": now,
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return token.decode("utf-8") if isinstance(token, bytes) else token


def check_services():
    """检查前后端服务是否可用"""
    import urllib.request
    issues = []

    try:
        resp = urllib.request.urlopen(f"{API_URL}/docs", timeout=10)
        if resp.status != 200:
            issues.append(f"后端API异常: HTTP {resp.status}")
    except Exception as e:
        issues.append(f"后端API不可用: {e}")

    try:
        resp = urllib.request.urlopen(f"{BASE_URL}", timeout=10)
        if resp.status not in [200, 301, 302]:
            issues.append(f"前端异常: HTTP {resp.status}")
    except Exception as e:
        issues.append(f"前端不可用: {e}")

    return issues


def check_local_kline_data():
    """检查本地K线数据目录是否存在"""
    if not DATA_DIR.exists():
        return False, f"本地K线数据目录不存在: {DATA_DIR}"
    # 检查至少有一些数据文件
    csv_files = list(DATA_DIR.rglob("*.csv"))
    if len(csv_files) == 0:
        return False, "本地K线数据目录为空"
    return True, f"本地K线数据可用，共 {len(csv_files)} 个文件"


# ============================================================
# Fixtures
# ============================================================

@pytest.fixture(scope="session")
def service_check():
    """会话级别的服务检查"""
    issues = check_services()
    if issues:
        pytest.fail(f"服务不可用: {'; '.join(issues)}")
    return True


@pytest.fixture(scope="session")
def kline_data_check():
    """会话级别的本地K线数据检查"""
    ok, msg = check_local_kline_data()
    if not ok:
        pytest.skip(f"跳过K线相关测试: {msg}")
    return msg


# ============================================================
# 测试基类
# ============================================================

class E2ETestBase:
    """E2E测试基类，提供公共方法"""

    async def setup_authenticated_page(self, browser):
        """创建已认证的页面"""
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            locale="zh-CN",
        )
        page = await context.new_page()
        token = gen_token()
        await page.goto(f"{BASE_URL}/login")
        await page.evaluate(
            """(t) => {
                localStorage.setItem('agiquant_token', t);
                localStorage.setItem('agiquant_user', JSON.stringify({
                    username: 'admin', user_id: 1, is_staff: true
                }));
            }""",
            token,
        )
        return page, context

    async def goto_page(self, page, url, wait_extra=3000):
        """安全导航"""
        try:
            await page.goto(f"{BASE_URL}{url}", wait_until="domcontentloaded", timeout=20000)
            await page.wait_for_timeout(wait_extra)
            return page.url
        except Exception as e:
            return page.url

    async def assert_visible(self, page, selector, test_name):
        """断言元素可见"""
        try:
            await page.wait_for_selector(selector, timeout=5000)
            assert True, f"{test_name}: 元素可见"
        except Exception:
            pytest.fail(f"{test_name}: 元素 '{selector}' 不可见")


# ============================================================
# 测试类 1: 仪表盘与认证
# ============================================================

@pytest.mark.e2e
@pytest.mark.smoke
class TestDashboardAuth(E2ETestBase):
    """仪表盘与认证 E2E 测试"""

    async def test_login_page_ui(self, browser, service_check):
        """登录页UI元素验证"""
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            locale="zh-CN",
        )
        page = await context.new_page()
        try:
            await page.goto(f"{BASE_URL}/login", wait_until="domcontentloaded", timeout=15000)
            await page.wait_for_timeout(3000)

            # 页面容器
            assert await page.locator(".login-page, .login-container").count() > 0, "登录页容器不存在"

            # 用户名输入框
            assert await page.locator('input').count() >= 2, "输入框数量不足"

            # 登录按钮
            login_btn = page.locator('button:has-text("登录")').first
            if await login_btn.count() == 0:
                login_btn = page.locator('button[type="submit"]').first
            assert await login_btn.count() > 0, "登录按钮不存在"

            # Logo/标题
            title = page.locator(".login-title, h1")
            assert await title.count() > 0, "标题不存在"

        finally:
            await page.close()
            await context.close()

    async def test_unauthenticated_redirect(self, browser, service_check):
        """未认证用户重定向到登录页"""
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            locale="zh-CN",
        )
        page = await context.new_page()
        try:
            await page.goto(f"{BASE_URL}/dashboard", wait_until="domcontentloaded", timeout=15000)
            await page.wait_for_timeout(3000)
            assert "/login" in page.url, f"未认证用户未被重定向到登录页, URL: {page.url}"

            await page.goto(f"{BASE_URL}/strategy", wait_until="domcontentloaded", timeout=15000)
            await page.wait_for_timeout(2000)
            assert "/login" in page.url, "策略页未认证未重定向"

            await page.goto(f"{BASE_URL}/backtest", wait_until="domcontentloaded", timeout=15000)
            await page.wait_for_timeout(2000)
            assert "/login" in page.url, "回测页未认证未重定向"
        finally:
            await page.close()
            await context.close()

    async def test_dashboard_cards(self, browser, service_check):
        """仪表盘卡片渲染"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/dashboard", wait_extra=5000)

            # 仪表盘页面容器
            assert await page.locator(".dashboard-page").count() > 0, "仪表盘页面容器不存在"

            # 统计卡片
            stat_cards = page.locator(".stat-card")
            card_count = await stat_cards.count()
            assert card_count > 0, "仪表盘统计卡片不存在"

            # 图表区域
            chart = page.locator("canvas, .chart-container, .echarts")
            has_chart = await chart.count() > 0
            assert has_chart or card_count > 0, "仪表盘无图表也无卡片"

        finally:
            await page.close()
            await context.close()

    async def test_navigation_menu(self, browser, service_check):
        """侧边导航菜单"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/dashboard", wait_extra=3000)

            # 侧边菜单
            sidebar = page.locator(".el-menu, .sidebar, .side-menu")
            assert await sidebar.count() > 0, "侧边菜单不存在"

            # 菜单项
            menu_items = page.locator(".el-menu-item, .el-sub-menu__title")
            menu_count = await menu_items.count()
            assert menu_count >= 3, f"菜单项数量不足: {menu_count}"

        finally:
            await page.close()
            await context.close()

    async def test_user_dropdown(self, browser, service_check):
        """用户信息下拉菜单"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/dashboard", wait_extra=3000)

            # 用户区域
            user_area = page.locator(".user-info, .avatar, .el-dropdown")
            if await user_area.count() == 0:
                user_area = page.locator(".header-right, .navbar-right").first
            assert await user_area.count() > 0, "用户信息区域不存在"

        finally:
            await page.close()
            await context.close()


# ============================================================
# 测试类 2: 行情中心与K线图表
# ============================================================

@pytest.mark.e2e
@pytest.mark.smoke
class TestMarketKline(E2ETestBase):
    """行情中心与K线图表 E2E 测试"""

    async def test_market_center_basic(self, browser, service_check):
        """行情中心基础页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/market", wait_extra=5000)

            # 页面容器
            assert await page.locator(".market-center").count() > 0, "行情中心容器不存在"

            # 市场树
            assert await page.locator(".market-tree").count() > 0, "市场树不存在"

            # 搜索框
            search = page.locator('input[placeholder*="搜索"]').first
            assert await search.count() > 0, "搜索框不存在"

            # 行情表格
            assert await page.locator(".el-table").count() > 0, "行情表格不存在"

        finally:
            await page.close()
            await context.close()

    async def test_market_tree_click(self, browser, service_check):
        """市场树节点点击切换"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/market", wait_extra=5000)

            # 点击A股节点
            stock_node = page.locator(".tree-node:has-text('A股')")
            if await stock_node.count() == 0:
                stock_node = page.locator(".tree-node").filter(has_text="A股")
            assert await stock_node.count() > 0, "A股节点不存在"

            await stock_node.first.click()
            await page.wait_for_timeout(3000)

            # 检查子节点
            sub_nodes = page.locator(".sub-node")
            sub_count = await sub_nodes.count()
            assert sub_count > 0, "A股子节点不存在"

            # 点击子节点
            await sub_nodes.first.click()
            await page.wait_for_timeout(2000)

        finally:
            await page.close()
            await context.close()

    @pytest.mark.slow
    async def test_kline_chart_load(self, browser, service_check, kline_data_check):
        """K线图表加载验证（使用本地真实K线数据）"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            # 验证本地K线数据存在
            symbol = "600519"
            kline_path = DATA_DIR / "sse" / "600" / f"{symbol}_d.csv"
            assert kline_path.exists(), f"本地K线数据文件不存在: {kline_path}"

            await self.goto_page(page, f"/kline/{symbol}", wait_extra=5000)

            # K线页面容器
            assert await page.locator(".kline-page").count() > 0, "K线页面容器不存在"

            # 图表容器
            assert await page.locator(".chart-container").count() > 0, "图表容器不存在"

            # Canvas元素（ECharts渲染）
            canvas_count = await page.locator("canvas").count()
            assert canvas_count > 0, "K线图表Canvas元素不存在"

            # 工具栏
            assert await page.locator(".chart-toolbar").count() > 0, "图表工具栏不存在"

        finally:
            await page.close()
            await context.close()

    @pytest.mark.slow
    async def test_kline_period_switch(self, browser, service_check, kline_data_check):
        """K线周期切换（使用本地真实数据）"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            symbol = "600519"
            await self.goto_page(page, f"/kline/{symbol}", wait_extra=5000)

            # 分段控件（周期选择器）
            segs = page.locator(".el-segmented")
            seg_count = await segs.count()
            assert seg_count > 0, "周期选择器不存在"

            # 切换周期
            items = segs.first.locator(".el-segmented__item, button")
            item_count = await items.count()
            if item_count > 1:
                await items.nth(1).click()
                await page.wait_for_timeout(3000)

            # 验证图表仍然存在
            canvas_count = await page.locator("canvas").count()
            assert canvas_count > 0, "切换周期后Canvas不存在"

        finally:
            await page.close()
            await context.close()

    async def test_datasource_page(self, browser, service_check):
        """数据源管理页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/datasource", wait_extra=5000)

            # 页面容器
            assert await page.locator(".datasource-page").count() > 0, "数据源页面容器不存在"

            # 路由状态面板
            assert await page.locator(".route-status-card").count() > 0, "路由状态面板不存在"

            # 类型树
            assert await page.locator(".type-tree").count() > 0, "类型树不存在"

        finally:
            await page.close()
            await context.close()


# ============================================================
# 测试类 3: 策略管理与回测
# ============================================================

@pytest.mark.e2e
class TestStrategyBacktest(E2ETestBase):
    """策略管理与回测 E2E 测试"""

    async def test_strategy_template_page(self, browser, service_check):
        """策略模板页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/strategy", wait_extra=5000)

            # 页面容器
            assert await page.locator(".strategy-page").count() > 0, "策略模板页面容器不存在"

            # 统计卡片
            stat_cards = page.locator(".stat-card")
            assert await stat_cards.count() > 0, "统计卡片不存在"

            # 分类Tab
            tabs = page.locator(".el-tabs__item")
            tab_count = await tabs.count()
            assert tab_count > 0, "分类Tab不存在"

            # 模板卡片或表格
            content = page.locator(".strategy-card, .el-card, .el-table")
            assert await content.count() > 0, "策略内容不存在"

        finally:
            await page.close()
            await context.close()

    async def test_strategy_instance_page(self, browser, service_check):
        """策略实例页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/strategy-instance", wait_extra=5000)

            # 页面容器
            container = page.locator(".instance-page, .strategy-instance-page")
            has_container = await container.count() > 0
            # 回退：检查是否有表格
            has_table = await page.locator(".el-table").count() > 0
            assert has_container or has_table, "策略实例页面无内容"

        finally:
            await page.close()
            await context.close()

    async def test_strategy_combo_page(self, browser, service_check):
        """策略组合页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/strategy-combo", wait_extra=5000)

            # 页面容器或表格
            container = page.locator(".combo-page, .strategy-combo-page")
            has_table = await page.locator(".el-table").count() > 0
            has_container = await container.count() > 0
            assert has_container or has_table, "策略组合页面无内容"

        finally:
            await page.close()
            await context.close()

    async def test_strategy_studio_page(self, browser, service_check):
        """策略开发页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/studio", wait_extra=5000)

            # 页面容器
            container = page.locator(".studio-page, .strategy-studio-page")
            has_container = await container.count() > 0
            # 编辑器
            editor = page.locator(".monaco-editor, .code-editor, .editor-container, textarea")
            has_editor = await editor.count() > 0
            assert has_container or has_editor, "策略开发页面无内容"

        finally:
            await page.close()
            await context.close()

    async def test_backtest_page(self, browser, service_check):
        """回测分析页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/backtest", wait_extra=5000)

            # 页面容器或表格
            container = page.locator(".backtest-page, .backtest-list-page")
            has_table = await page.locator(".el-table").count() > 0
            has_container = await container.count() > 0
            assert has_container or has_table, "回测页面无内容"

            # 创建回测按钮
            add_btn = page.locator('button:has-text("回测"), button:has-text("创建")').first
            assert await add_btn.count() > 0, "回测创建按钮不存在"

        finally:
            await page.close()
            await context.close()

    async def test_optimizer_page(self, browser, service_check):
        """参数优化页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/optimizer", wait_extra=5000)

            # 页面容器或表格
            container = page.locator(".optimizer-page, .optimization-page")
            has_table = await page.locator(".el-table").count() > 0
            has_container = await container.count() > 0
            assert has_container or has_table, "参数优化页面无内容"

        finally:
            await page.close()
            await context.close()


# ============================================================
# 测试类 4: 交易管理与风控
# ============================================================

@pytest.mark.e2e
class TestTradeRisk(E2ETestBase):
    """交易管理与风控 E2E 测试"""

    async def test_trade_template_page(self, browser, service_check):
        """交易模板页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/trade-template", wait_extra=5000)

            # 页面容器或表格
            container = page.locator(".trade-template-page, .template-page")
            has_table = await page.locator(".el-table").count() > 0
            has_cards = await page.locator(".el-card").count() > 0
            has_container = await container.count() > 0
            assert has_container or has_table or has_cards, "交易模板页面无内容"

        finally:
            await page.close()
            await context.close()

    async def test_account_page(self, browser, service_check):
        """账户管理页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/account", wait_extra=5000)

            # 页面容器或表格
            container = page.locator(".account-page, .account-management-page")
            has_table = await page.locator(".el-table").count() > 0
            has_cards = await page.locator(".el-card").count() > 0
            has_container = await container.count() > 0
            assert has_container or has_table or has_cards, "账户管理页面无内容"

        finally:
            await page.close()
            await context.close()

    async def test_trade_plan_page(self, browser, service_check):
        """交易计划页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/trade-plan", wait_extra=5000)

            # 页面容器或表格
            container = page.locator(".trade-plan-page, .plan-page")
            has_table = await page.locator(".el-table").count() > 0
            has_container = await container.count() > 0
            assert has_container or has_table, "交易计划页面无内容"

        finally:
            await page.close()
            await context.close()

    async def test_trade_signal_page(self, browser, service_check):
        """交易信号页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/trade-signal", wait_extra=5000)

            # 页面容器或表格
            container = page.locator(".trade-signal-page, .signal-page")
            has_table = await page.locator(".el-table").count() > 0
            has_container = await container.count() > 0
            assert has_container or has_table, "交易信号页面无内容"

        finally:
            await page.close()
            await context.close()

    async def test_position_page(self, browser, service_check):
        """持仓管理页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/position", wait_extra=5000)

            # 页面容器或表格
            container = page.locator(".position-page, .position-management-page")
            has_table = await page.locator(".el-table").count() > 0
            has_container = await container.count() > 0
            assert has_container or has_table, "持仓管理页面无内容"

        finally:
            await page.close()
            await context.close()

    async def test_trade_detail_page(self, browser, service_check):
        """成交明细页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/trade-detail", wait_extra=5000)

            # 页面容器或表格
            container = page.locator(".trade-detail-page, .detail-page")
            has_table = await page.locator(".el-table").count() > 0
            has_container = await container.count() > 0
            assert has_container or has_table, "成交明细页面无内容"

        finally:
            await page.close()
            await context.close()

    async def test_risk_monitor_pages(self, browser, service_check):
        """风控监控页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            # 策略监控
            await self.goto_page(page, "/strategy-monitor", wait_extra=3000)
            container = page.locator(".monitor-page, .strategy-monitor-page")
            has_table = await page.locator(".el-table").count() > 0
            has_container = await container.count() > 0
            assert has_container or has_table, "策略监控页面无内容"

            # 资金监控
            await self.goto_page(page, "/fund-monitor", wait_extra=3000)
            container2 = page.locator(".monitor-page, .fund-monitor-page")
            has_chart = await page.locator("canvas, .chart-container").count() > 0
            has_table2 = await page.locator(".el-table").count() > 0
            has_container2 = await container2.count() > 0
            assert has_container2 or has_table2 or has_chart, "资金监控页面无内容"

        finally:
            await page.close()
            await context.close()


# ============================================================
# 测试类 5: 配置管理
# ============================================================

@pytest.mark.e2e
class TestConfigManagement(E2ETestBase):
    """配置管理 E2E 测试"""

    async def test_trading_interface_page(self, browser, service_check):
        """交易接口管理页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/trading-interface", wait_extra=5000)

            # 页面容器
            assert await page.locator(".trading-interface-page").count() > 0, "交易接口管理页面容器不存在"

            # 账户模式说明
            assert await page.locator(".mode-explain").count() > 0, "账户模式说明不存在"

            # 降级策略
            assert await page.locator("text=降级策略").count() > 0, "降级策略不存在"

        finally:
            await page.close()
            await context.close()

    async def test_ai_models_page(self, browser, service_check):
        """AI模型管理页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/ai-models", wait_extra=5000)

            # 页面容器或表格
            container = page.locator(".ai-models-page, .model-page")
            has_table = await page.locator(".el-table").count() > 0
            has_cards = await page.locator(".el-card").count() > 0
            has_container = await container.count() > 0
            assert has_container or has_table or has_cards, "AI模型管理页面无内容"

        finally:
            await page.close()
            await context.close()


# ============================================================
# 测试类 6: 监控中心与报告
# ============================================================

@pytest.mark.e2e
class TestMonitorReport(E2ETestBase):
    """监控中心与报告 E2E 测试"""

    async def test_notification_page(self, browser, service_check):
        """消息中心页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/notification", wait_extra=5000)

            # 页面容器或表格
            container = page.locator(".notification-page, .message-page")
            has_table = await page.locator(".el-table").count() > 0
            has_container = await container.count() > 0
            assert has_container or has_table, "消息中心页面无内容"

        finally:
            await page.close()
            await context.close()

    async def test_api_monitor_page(self, browser, service_check):
        """接口监控页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/api-monitor", wait_extra=3000)

            # 页面容器或表格
            container = page.locator(".monitor-page, .api-monitor-page")
            has_table = await page.locator(".el-table").count() > 0
            has_chart = await page.locator("canvas, .chart-container").count() > 0
            has_container = await container.count() > 0
            assert has_container or has_table or has_chart, "接口监控页面无内容"

        finally:
            await page.close()
            await context.close()

    async def test_report_pages(self, browser, service_check):
        """报告管理页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            # 账户绩效
            await self.goto_page(page, "/report-account", wait_extra=3000)
            container = page.locator(".report-page, .report-account-page")
            has_table = await page.locator(".el-table").count() > 0
            has_container = await container.count() > 0
            assert has_container or has_table, "账户绩效页面无内容"

            # 计划绩效
            await self.goto_page(page, "/report-plan", wait_extra=3000)
            container2 = page.locator(".report-page, .report-plan-page")
            has_table2 = await page.locator(".el-table").count() > 0
            has_container2 = await container2.count() > 0
            assert has_container2 or has_table2, "计划绩效页面无内容"

        finally:
            await page.close()
            await context.close()


# ============================================================
# 测试类 7: 系统管理
# ============================================================

@pytest.mark.e2e
class TestSystemManagement(E2ETestBase):
    """系统管理 E2E 测试"""

    async def test_user_management_page(self, browser, service_check):
        """用户管理页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/user", wait_extra=5000)

            # 页面容器或表格
            container = page.locator(".user-page, .user-management-page")
            has_table = await page.locator(".el-table").count() > 0
            has_container = await container.count() > 0
            assert has_container or has_table, "用户管理页面无内容"

        finally:
            await page.close()
            await context.close()

    async def test_role_page(self, browser, service_check):
        """角色权限页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/role", wait_extra=5000)

            # 页面容器或表格
            container = page.locator(".role-page, .role-management-page")
            has_table = await page.locator(".el-table").count() > 0
            has_container = await container.count() > 0
            assert has_container or has_table, "角色权限页面无内容"

        finally:
            await page.close()
            await context.close()

    async def test_audit_page(self, browser, service_check):
        """审计日志页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            await self.goto_page(page, "/audit", wait_extra=5000)

            # 页面容器或表格
            container = page.locator(".audit-page, .audit-log-page")
            has_table = await page.locator(".el-table").count() > 0
            has_container = await container.count() > 0
            assert has_container or has_table, "审计日志页面无内容"

        finally:
            await page.close()
            await context.close()


# ============================================================
# 测试类 8: 完整业务流程
# ============================================================

@pytest.mark.e2e
@pytest.mark.slow
class TestFullWorkflows(E2ETestBase):
    """完整业务流程 E2E 测试"""

    async def test_login_to_dashboard_flow(self, browser, service_check):
        """流程1: 登录 -> 仪表盘 -> 导航 -> 多个页面"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            # 仪表盘
            await self.goto_page(page, "/dashboard", wait_extra=3000)
            assert "/dashboard" in page.url or await page.locator(".dashboard-page").count() > 0

            # 行情中心
            await self.goto_page(page, "/market", wait_extra=3000)
            assert "/market" in page.url or await page.locator(".market-center").count() > 0

            # 策略模板
            await self.goto_page(page, "/strategy", wait_extra=3000)
            assert "/strategy" in page.url or await page.locator(".strategy-page").count() > 0

            # 回测
            await self.goto_page(page, "/backtest", wait_extra=3000)
            assert "/backtest" in page.url or await page.locator(".backtest-page, .backtest-list-page, .el-table").count() > 0

            # 交易模板
            await self.goto_page(page, "/trade-template", wait_extra=3000)
            assert "/trade-template" in page.url or await page.locator(".trade-template-page, .template-page, .el-table, .el-card").count() > 0

            # 数据源
            await self.goto_page(page, "/datasource", wait_extra=3000)
            assert "/datasource" in page.url or await page.locator(".datasource-page").count() > 0

        finally:
            await page.close()
            await context.close()

    @pytest.mark.slow
    async def test_market_to_kline_flow(self, browser, service_check, kline_data_check):
        """流程2: 行情中心 -> K线图表（使用本地真实K线数据）"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            # 进入行情中心
            await self.goto_page(page, "/market", wait_extra=5000)
            assert await page.locator(".market-center").count() > 0

            # 点击A股节点
            stock_node = page.locator(".tree-node:has-text('A股')")
            if await stock_node.count() == 0:
                stock_node = page.locator(".tree-node").filter(has_text="A股")
            if await stock_node.count() > 0:
                await stock_node.first.click()
                await page.wait_for_timeout(3000)

            # 验证本地K线数据存在
            symbol = "510050"
            kline_path = DATA_DIR / "sse" / "510" / f"{symbol}_d.csv"
            assert kline_path.exists(), f"本地K线数据文件不存在: {kline_path}"

            # 直接导航到K线页
            await self.goto_page(page, f"/kline/{symbol}", wait_extra=5000)
            assert "/kline/" in page.url
            assert await page.locator(".chart-container").count() > 0

            # 周期切换
            segs = page.locator(".el-segmented")
            if await segs.count() > 0:
                items = segs.first.locator(".el-segmented__item, button")
                if await items.count() > 1:
                    await items.nth(1).click()
                    await page.wait_for_timeout(2000)
                    assert await page.locator("canvas").count() > 0, "切换周期后图表消失"

        finally:
            await page.close()
            await context.close()

    async def test_config_management_flow(self, browser, service_check):
        """流程3: 配置管理 -> 数据源/交易接口/AI模型"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            # 数据源管理
            await self.goto_page(page, "/datasource", wait_extra=3000)
            assert await page.locator(".datasource-page").count() > 0

            # 交易接口管理
            await self.goto_page(page, "/trading-interface", wait_extra=3000)
            assert await page.locator(".trading-interface-page").count() > 0

            # AI模型管理
            await self.goto_page(page, "/ai-models", wait_extra=3000)
            assert "/ai-models" in page.url

        finally:
            await page.close()
            await context.close()

    async def test_monitor_report_flow(self, browser, service_check):
        """流程4: 监控中心 -> 策略/资金/接口/系统监控 -> 报告"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            # 策略监控
            await self.goto_page(page, "/strategy-monitor", wait_extra=2000)
            assert "/strategy-monitor" in page.url

            # 资金监控
            await self.goto_page(page, "/fund-monitor", wait_extra=2000)
            assert "/fund-monitor" in page.url

            # 接口监控
            await self.goto_page(page, "/api-monitor", wait_extra=2000)
            assert "/api-monitor" in page.url

            # 账户绩效报告
            await self.goto_page(page, "/report-account", wait_extra=2000)
            assert "/report-account" in page.url

            # 计划绩效报告
            await self.goto_page(page, "/report-plan", wait_extra=2000)
            assert "/report-plan" in page.url

        finally:
            await page.close()
            await context.close()

    async def test_system_management_flow(self, browser, service_check):
        """流程5: 系统管理 -> 用户/角色/审计日志"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            # 用户管理
            await self.goto_page(page, "/user", wait_extra=2000)
            assert "/user" in page.url

            # 角色权限
            await self.goto_page(page, "/role", wait_extra=2000)
            assert "/role" in page.url

            # 审计日志
            await self.goto_page(page, "/audit", wait_extra=2000)
            assert "/audit" in page.url

        finally:
            await page.close()
            await context.close()

    async def test_trade_risk_workflow(self, browser, service_check):
        """流程6: 交易模板 -> 交易计划 -> 交易信号 -> 持仓 -> 风控监控"""
        page, context = await self.setup_authenticated_page(browser)
        try:
            # 交易模板
            await self.goto_page(page, "/trade-template", wait_extra=2000)
            assert "/trade-template" in page.url

            # 账户管理
            await self.goto_page(page, "/account", wait_extra=2000)
            assert "/account" in page.url

            # 交易计划
            await self.goto_page(page, "/trade-plan", wait_extra=2000)
            assert "/trade-plan" in page.url

            # 交易信号
            await self.goto_page(page, "/trade-signal", wait_extra=2000)
            assert "/trade-signal" in page.url

            # 持仓管理
            await self.goto_page(page, "/position", wait_extra=2000)
            assert "/position" in page.url

            # 成交明细
            await self.goto_page(page, "/trade-detail", wait_extra=2000)
            assert "/trade-detail" in page.url

            # 风控 - 策略监控
            await self.goto_page(page, "/strategy-monitor", wait_extra=2000)
            assert "/strategy-monitor" in page.url

        finally:
            await page.close()
            await context.close()


# ============================================================
# 测试类 9: K线数据本地验证（同步测试，不需要浏览器）
# ============================================================

@pytest.mark.e2e
class TestKlineDataValidation:
    """K线本地数据验证测试（纯数据验证，不需要浏览器）"""

    def test_local_kline_data_exists(self, kline_data_check):
        """验证本地K线数据目录存在且有数据"""
        csv_files = list(DATA_DIR.rglob("*.csv"))
        assert len(csv_files) > 0, "本地K线数据为空"

    def test_specific_kline_file(self, kline_data_check):
        """验证特定品种的K线数据文件存在"""
        # 验证上海A股
        sse_symbols = ["600519", "510050", "600036"]
        for sym in sse_symbols:
            prefix = sym[:3]
            path = DATA_DIR / "sse" / prefix / f"{sym}_d.csv"
            assert path.exists(), f"上证K线数据缺失: {sym} ({path})"

    def test_szse_kline_file(self, kline_data_check):
        """验证深证A股的K线数据文件存在"""
        # 验证深证A股
        szse_symbols = ["000001", "300750"]
        for sym in szse_symbols:
            prefix = sym[:3]
            path = DATA_DIR / "szse" / prefix / f"{sym}_d.csv"
            assert path.exists(), f"深证K线数据缺失: {sym} ({path})"

    def test_kline_data_format(self, kline_data_check):
        """验证K线数据格式正确"""
        path = DATA_DIR / "sse" / "600" / "600519_d.csv"
        assert path.exists()

        with open(path, "r", encoding="utf-8") as f:
            header = f.readline().strip()
            first_line = f.readline().strip()

        # 验证表头
        expected_cols = ["日期", "代码", "开盘", "最高", "最低", "收盘", "成交量"]
        for col in expected_cols:
            assert col in header, f"K线数据表头缺少列: {col}"

        # 验证数据行
        fields = first_line.split(",")
        assert len(fields) >= 7, f"K线数据行字段数不足: {len(fields)}"
        # 日期格式 YYYYMMDD
        assert len(fields[0]) == 8 and fields[0].isdigit(), f"日期格式错误: {fields[0]}"

    def test_kline_data_content_integrity(self, kline_data_check):
        """验证K线数据内容完整性（OHLCV非空）"""
        import csv
        path = DATA_DIR / "sse" / "600" / "600519_d.csv"
        assert path.exists()

        with open(path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            assert len(rows) >= 100, f"600519数据行数不足: {len(rows)}"

            # 检查前10行数据完整性
            for i, row in enumerate(rows[:10]):
                open_val = float(row.get("开盘", 0))
                high_val = float(row.get("最高", 0))
                low_val = float(row.get("最低", 0))
                close_val = float(row.get("收盘", 0))
                volume = float(row.get("成交量", 0))

                assert open_val > 0, f"第{i}行开盘价无效: {open_val}"
                assert high_val >= low_val, f"第{i}行最高价低于最低价"
                assert close_val >= low_val, f"第{i}行收盘价低于最低价"
                assert close_val <= high_val, f"第{i}行收盘价高于最高价"
                assert volume >= 0, f"第{i}行成交量负数"


# ============================================================
# 使用 pytest-playwright 的 playwright fixture 运行
# 如果不需要 playwright fixture（使用手动browser管理），则跳过
# ============================================================

# 以下测试使用 pytest-playwright 的 page fixture 作为备选方案
# 运行方式: pytest test/test_e2e_all.py -v -k "PlaywrightFixture" --browser chromium

@pytest.mark.e2e
@pytest.mark.skip(reason="需要手动启动前后端服务，使用 TestDashboardAuth 等类运行")
class TestWithPlaywrightFixture:
    """使用 pytest-playwright fixture 的测试（需要 --browser 参数）"""

    async def test_login_page_with_fixture(self, page):
        """使用 playwright page fixture 测试登录页"""
        await page.goto(f"{BASE_URL}/login", wait_until="domcontentloaded", timeout=15000)
        await page.wait_for_timeout(3000)
        assert await page.locator(".login-page, .login-container").count() > 0


# ============================================================
# 命令行独立运行入口
# ============================================================

def run_all_e2e():
    """独立运行所有E2E测试（不使用pytest）"""
    import subprocess

    test_files = [
        "test/playwright_test_market_kline_datasource.py",
        "test/playwright_test_strategy_backtest.py",
        "test/playwright_test_trade_risk.py",
        "test/playwright_test_config_monitor.py",
        "test/playwright_test_dashboard_auth.py",
    ]

    all_passed = True
    for test_file in test_files:
        print(f"\n{'='*60}")
        print(f"运行: {test_file}")
        print(f"{'='*60}")
        result = subprocess.run(
            [sys.executable, test_file],
            cwd=str(Path(__file__).parent.parent),
        )
        if result.returncode != 0:
            all_passed = False
            print(f"❌ {test_file} 失败")

    return all_passed


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--run-all":
        ok = run_all_e2e()
        sys.exit(0 if ok else 1)
    else:
        print("E2E 测试入口文件")
        print()
        print("使用 pytest 运行:")
        print("  pytest test/test_e2e_all.py -v -m e2e        # 所有E2E测试")
        print("  pytest test/test_e2e_all.py -v -m smoke      # 冒烟测试")
        print("  pytest test/test_e2e_all.py -v -m e2e -k TestMarketKline  # 行情K线测试")
        print()
        print("独立运行所有测试文件:")
        print("  python test/test_e2e_all.py --run-all")
        print()
        print("注意: 需要先启动前后端服务")
        sys.exit(0)
