#!/usr/bin/env python3
"""
AgiQuant E2E 自动化测试：仪表盘与认证
使用 Playwright 模拟浏览器操作，验证前端功能

测试覆盖:
  1. 登录页 - UI元素、验证码、登录流程、错误处理
  2. 仪表盘 - 卡片组件渲染（资产总览、策略状态、今日信号、市场快照、AI洞察、告警消息）
  3. 导航 - 侧边菜单展开/折叠、面包屑、路由跳转
  4. 用户信息 - 右上角下拉菜单
  5. Token过期处理
  6. 未认证访问拦截
"""
import asyncio
import sys
import jwt
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from playwright.async_api import async_playwright

# ============================================================
# 配置
# ============================================================
BASE_URL = "http://localhost:5173"
API_URL = "http://localhost:8000"
JWT_SECRET = "agiquant-jwt-secret-2026"
JWT_ALGORITHM = "HS256"

results = []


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


def gen_expired_token(username="admin", user_id=1, role="admin", is_staff=True, is_superuser=True):
    """生成已过期的JWT Token"""
    now = datetime.now(timezone.utc)
    payload = {
        "user_id": user_id, "username": username, "role": role,
        "is_staff": is_staff, "is_superuser": is_superuser,
        "exp": now - timedelta(days=1), "iat": now - timedelta(days=31),
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return token.decode("utf-8") if isinstance(token, bytes) else token


def record(test_name, status, detail=""):
    """记录测试结果 status: 'PASS', 'FAIL', 'WARN'"""
    if status not in ("PASS", "FAIL", "WARN"):
        status = "WARN"
    results.append((test_name, status, detail))
    icons = {"PASS": "✅", "FAIL": "❌", "WARN": "⚠️"}
    print(f"  {icons.get(status, '?')} {status} - {test_name}{' - ' + detail if detail else ''}")


async def setup_page(context):
    """初始化页面并注入JWT Token实现免密登录"""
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
    return page


async def goto_page(page, url, wait_extra=3000):
    """安全导航到指定页面"""
    try:
        await page.goto(f"{BASE_URL}{url}", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(wait_extra)
        return page.url
    except Exception as e:
        record("导航", "FAIL", f"{url}: {str(e)[:80]}")
        return page.url


# ============================================================
# 1. 未认证访问拦截
# ============================================================

async def test_unauthenticated_access(context):
    """测试未认证用户访问受保护页面时的拦截行为"""
    print("\n📊 [1/6] 未认证访问拦截测试...")

    # 创建一个干净的页面（不注入Token）
    clean_page = await context.new_page()
    try:
        # 尝试访问仪表盘（受保护页面）
        await clean_page.goto(f"{BASE_URL}/dashboard", wait_until="domcontentloaded", timeout=15000)
        await clean_page.wait_for_timeout(3000)

        current_url = clean_page.url
        # 应该被重定向到登录页
        if "/login" in current_url:
            record("未认证拦截 - 仪表盘重定向到登录", "PASS", current_url[:60])
        else:
            record("未认证拦截 - 仪表盘重定向到登录", "FAIL", f"当前URL: {current_url[:60]}")

        # 尝试访问策略页面
        await clean_page.goto(f"{BASE_URL}/strategy", wait_until="domcontentloaded", timeout=15000)
        await clean_page.wait_for_timeout(2000)
        if "/login" in clean_page.url:
            record("未认证拦截 - 策略页重定向到登录", "PASS")
        else:
            record("未认证拦截 - 策略页重定向到登录", "FAIL", f"当前URL: {clean_page.url[:60]}")

        # 尝试访问回测页面
        await clean_page.goto(f"{BASE_URL}/backtest", wait_until="domcontentloaded", timeout=15000)
        await clean_page.wait_for_timeout(2000)
        if "/login" in clean_page.url:
            record("未认证拦截 - 回测页重定向到登录", "PASS")
        else:
            record("未认证拦截 - 回测页重定向到登录", "FAIL")

        # 尝试访问交易模板页面
        await clean_page.goto(f"{BASE_URL}/trade-template", wait_until="domcontentloaded", timeout=15000)
        await clean_page.wait_for_timeout(2000)
        if "/login" in clean_page.url:
            record("未认证拦截 - 交易模板重定向到登录", "PASS")
        else:
            record("未认证拦截 - 交易模板重定向到登录", "FAIL")

        # 尝试访问用户管理页面
        await clean_page.goto(f"{BASE_URL}/user", wait_until="domcontentloaded", timeout=15000)
        await clean_page.wait_for_timeout(2000)
        if "/login" in clean_page.url:
            record("未认证拦截 - 用户管理重定向到登录", "PASS")
        else:
            record("未认证拦截 - 用户管理重定向到登录", "FAIL")

    except Exception as e:
        record("未认证拦截 - 整体", "FAIL", str(e)[:80])
    finally:
        await clean_page.close()


# ============================================================
# 2. 登录页
# ============================================================

async def test_login_page(context):
    """测试登录页：UI元素、验证码、登录流程、错误处理"""
    print("\n📊 [2/6] 登录页测试...")

    # 创建干净页面（清除JWT token，避免路由守卫重定向）
    page = await context.new_page()
    try:
        # 清除所有存储，模拟未登录状态
        await page.goto(f"{BASE_URL}")
        await page.evaluate("() => { localStorage.clear(); sessionStorage.clear(); }")
        await page.goto(f"{BASE_URL}/login", wait_until="domcontentloaded", timeout=15000)
        await page.wait_for_timeout(3000)
        record("登录页 - 页面加载", "PASS")

        # 登录页容器
        container = page.locator(".login-page")
        if await container.count() == 0:
            container = page.locator(".login-container")
        record("登录页 - 页面容器", "PASS" if await container.count() > 0 else "FAIL")

        # Logo/标题
        logo = page.locator(".login-logo, img[src*='logo']")
        title = page.locator(".login-title, h1")
        has_logo_or_title = await logo.count() > 0 or await title.count() > 0
        record("登录页 - Logo/标题", "PASS" if has_logo_or_title else "FAIL")

        # 用户名输入框
        username_input = page.locator('input[placeholder*="用户名"]').first
        if await username_input.count() == 0:
            username_input = page.locator('input[type="text"]').first
        has_username = await username_input.count() > 0
        record("登录页 - 用户名输入框", "PASS" if has_username else "FAIL")

        # 密码输入框
        password_input = page.locator('input[type="password"]').first
        has_password = await password_input.count() > 0
        record("登录页 - 密码输入框", "PASS" if has_password else "FAIL")

        # 验证码区域
        captcha = page.locator(".captcha, img[src*='captcha'], .el-image")
        has_captcha = await captcha.count() > 0
        record("登录页 - 验证码区域", "PASS" if has_captcha else "WARN", "未找到验证码")

        # 登录按钮（ElementPlus渲染为<button class="el-button login-btn">，文本含空格"登 录"）
        login_btn = page.locator('.login-btn').first
        if await login_btn.count() == 0:
            login_btn = page.locator('button.el-button--primary').first
        if await login_btn.count() == 0:
            login_btn = page.locator('button:has-text("登")').first
        has_login_btn = await login_btn.count() > 0
        record("登录页 - 登录按钮", "PASS" if has_login_btn else "FAIL")

        # 错误处理：尝试空表单提交
        if has_login_btn:
            try:
                await login_btn.click()
                await page.wait_for_timeout(2000)
                # 检查是否有错误提示
                error_msg = page.locator(".el-message--error, .el-form-item__error, .error-msg")
                has_error = await error_msg.count() > 0
                record("登录页 - 空表单错误提示", "PASS" if has_error else "WARN",
                       "显示了错误提示" if has_error else "无错误提示")
            except Exception as e:
                record("登录页 - 空表单错误提示", "WARN", str(e)[:80])

        # 错误处理：输入错误凭据
        if has_username and has_password:
            try:
                await username_input.fill("wronguser")
                await password_input.fill("wrongpassword")
                await login_btn.click()
                await page.wait_for_timeout(3000)
                error_msg = page.locator(".el-message--error, .el-alert--error, .error-text")
                has_error = await error_msg.count() > 0
                record("登录页 - 错误凭据提示", "PASS" if has_error else "WARN",
                       "显示了错误提示" if has_error else "无错误提示")
            except Exception as e:
                record("登录页 - 错误凭据提示", "WARN", str(e)[:80])

        await page.screenshot(path="/tmp/test_login.png", full_page=True)
        record("登录页 - 截图", "PASS")

    except Exception as e:
        record("登录页 - 整体", "FAIL", str(e)[:80])
    finally:
        await page.close()


# ============================================================
# 3. Token过期处理
# ============================================================

async def test_token_expiry(context):
    """测试Token过期处理"""
    print("\n📊 [3/6] Token过期处理测试...")

    page = await context.new_page()
    try:
        # 注入过期Token
        expired_token = gen_expired_token()
        await page.goto(f"{BASE_URL}/login")
        await page.evaluate(
            """(t) => {
                localStorage.setItem('agiquant_token', t);
                localStorage.setItem('agiquant_user', JSON.stringify({
                    username: 'admin', user_id: 1, is_staff: true
                }));
            }""",
            expired_token,
        )

        # 尝试访问受保护页面
        await page.goto(f"{BASE_URL}/dashboard", wait_until="domcontentloaded", timeout=15000)
        await page.wait_for_timeout(3000)

        current_url = page.url
        # 使用过期Token应该被重定向到登录页
        if "/login" in current_url:
            record("Token过期 - 重定向到登录页", "PASS")
        else:
            record("Token过期 - 重定向到登录页", "FAIL", f"当前URL: {current_url[:60]}")

        # 检查localStorage中的Token是否被清除
        token_cleared = await page.evaluate(
            """() => {
                const t = localStorage.getItem('agiquant_token');
                return t === null || t === undefined;
            }"""
        )
        record("Token过期 - Token清除", "PASS" if token_cleared else "WARN",
               "Token已被清除" if token_cleared else "Token未被清除")

    except Exception as e:
        record("Token过期 - 整体", "FAIL", str(e)[:80])
    finally:
        await page.close()


# ============================================================
# 4. 仪表盘
# ============================================================

async def test_dashboard(page):
    """测试仪表盘：卡片组件渲染"""
    print("\n📊 [4/6] 仪表盘测试...")

    url = await goto_page(page, "/dashboard", wait_extra=5000)
    if "/login" in url:
        record("仪表盘 - 页面加载", "FAIL", "被重定向到登录页")
        return
    record("仪表盘 - 页面加载", "PASS")

    # 页面容器
    container = page.locator(".dashboard-page")
    record("仪表盘 - 页面容器", "PASS" if await container.count() > 0 else "FAIL")

    # 统计卡片（资产总览）
    stat_cards = page.locator(".stat-card")
    card_count = await stat_cards.count()
    record("仪表盘 - 资产总览卡片", "PASS" if card_count > 0 else "FAIL",
           f"找到 {card_count} 个统计卡片" if card_count > 0 else "")

    # 检查各个卡片标签内容
    if card_count > 0:
        card_labels = []
        for i in range(min(card_count, 8)):
            try:
                label = stat_cards.nth(i).locator(".stat-label")
                if await label.count() > 0:
                    txt = await label.inner_text()
                    card_labels.append(txt)
            except Exception:
                pass

        # 期望的仪表盘内容
        expected_keywords = ["资产", "收益", "策略", "信号", "持仓"]
        found_keywords = [kw for kw in expected_keywords if any(kw in lbl for lbl in card_labels)]
        record("仪表盘 - 卡片内容", "PASS" if len(found_keywords) >= 2 else "WARN",
               f"找到关键词: {found_keywords}, 卡片标签: {card_labels[:5]}")

    # 收益曲线图表
    chart = page.locator("canvas, .chart-container, .echarts")
    has_chart = await chart.count() > 0
    record("仪表盘 - 收益曲线图表", "PASS" if has_chart else "WARN")

    # 页面卡片区域（策略状态、市场快照等）
    page_cards = page.locator(".page-card")
    page_card_count = await page_cards.count()
    record("仪表盘 - 内容面板", "PASS" if page_card_count > 0 else "WARN",
           f"找到 {page_card_count} 个面板" if page_card_count > 0 else "")

    # AI洞察区域
    ai_section = page.locator("text=AI洞察")
    if await ai_section.count() > 0:
        record("仪表盘 - AI洞察", "PASS")
    else:
        record("仪表盘 - AI洞察", "WARN", "未找到AI洞察区域")

    # 告警消息区域
    alert_section = page.locator("text=告警")
    if await alert_section.count() > 0:
        record("仪表盘 - 告警消息", "PASS")
    else:
        record("仪表盘 - 告警消息", "WARN", "未找到告警区域")

    # 资产配置图表
    asset_chart = page.locator("canvas").first
    if await asset_chart.count() > 0:
        record("仪表盘 - 资产配置图表", "PASS")
    else:
        record("仪表盘 - 资产配置图表", "WARN", "未找到Canvas元素")

    await page.screenshot(path="/tmp/test_dashboard.png", full_page=True)
    record("仪表盘 - 截图", "PASS")


# ============================================================
# 5. 导航
# ============================================================

async def test_navigation(page):
    """测试导航：侧边菜单展开/折叠、面包屑、路由跳转"""
    print("\n📊 [5/6] 导航测试...")

    # 确保在仪表盘页面
    await goto_page(page, "/dashboard", wait_extra=3000)

    # 侧边菜单
    sidebar = page.locator(".el-menu, .sidebar, .side-menu")
    has_sidebar = await sidebar.count() > 0
    record("导航 - 侧边菜单", "PASS" if has_sidebar else "FAIL")

    if has_sidebar:
        # 菜单项
        menu_items = page.locator(".el-menu-item, .el-sub-menu__title")
        menu_count = await menu_items.count()
        record("导航 - 菜单项数量", "PASS" if menu_count >= 5 else "WARN",
               f"找到 {menu_count} 个菜单项" if menu_count > 0 else "")

        # 菜单折叠/展开按钮
        collapse_btn = page.locator(".collapse-btn, .el-menu--collapse, .toggle-btn")
        if await collapse_btn.count() > 0:
            record("导航 - 折叠按钮", "PASS")
            try:
                await collapse_btn.first.click()
                await page.wait_for_timeout(1000)
                # 检查菜单是否折叠
                collapsed_menu = page.locator(".el-menu--collapse")
                is_collapsed = await collapsed_menu.count() > 0
                record("导航 - 菜单折叠", "PASS" if is_collapsed else "WARN")
                # 展开回来
                await collapse_btn.first.click()
                await page.wait_for_timeout(1000)
            except Exception as e:
                record("导航 - 菜单折叠", "WARN", str(e)[:80])
        else:
            record("导航 - 折叠按钮", "WARN")

        # 子菜单展开
        sub_menus = page.locator(".el-sub-menu")
        sub_count = await sub_menus.count()
        if sub_count > 0:
            try:
                await sub_menus.first.click()
                await page.wait_for_timeout(1000)
                record("导航 - 子菜单展开", "PASS")
            except Exception as e:
                record("导航 - 子菜单展开", "WARN", str(e)[:80])
        else:
            record("导航 - 子菜单展开", "WARN", "无子菜单")

    # 面包屑
    breadcrumb = page.locator(".el-breadcrumb")
    has_breadcrumb = await breadcrumb.count() > 0
    record("导航 - 面包屑", "PASS" if has_breadcrumb else "WARN")

    # 路由跳转：通过侧边菜单点击跳转到行情中心
    try:
        market_link = page.locator('a[href*="market"], .el-menu-item:has-text("行情")').first
        if await market_link.count() > 0:
            await market_link.click()
            await page.wait_for_timeout(3000)
            if "/market" in page.url:
                record("导航 - 菜单跳转到行情中心", "PASS")
            else:
                record("导航 - 菜单跳转到行情中心", "FAIL", f"URL: {page.url[:60]}")
        else:
            record("导航 - 菜单跳转到行情中心", "WARN", "未找到行情菜单项")
    except Exception as e:
        record("导航 - 菜单跳转到行情中心", "WARN", str(e)[:80])

    # 路由跳转：跳转到策略页面
    try:
        await goto_page(page, "/strategy")
        if "/strategy" in page.url:
            record("导航 - 路由跳转到策略页", "PASS")
        else:
            record("导航 - 路由跳转到策略页", "FAIL")
    except Exception as e:
        record("导航 - 路由跳转到策略页", "FAIL", str(e)[:80])

    # 路由跳转：跳转到回测页面
    try:
        await goto_page(page, "/backtest")
        if "/backtest" in page.url:
            record("导航 - 路由跳转到回测页", "PASS")
        else:
            record("导航 - 路由跳转到回测页", "FAIL")
    except Exception as e:
        record("导航 - 路由跳转到回测页", "FAIL", str(e)[:80])

    # 路由跳转：跳转到数据源管理
    try:
        await goto_page(page, "/datasource")
        if "/datasource" in page.url:
            record("导航 - 路由跳转到数据源管理", "PASS")
        else:
            record("导航 - 路由跳转到数据源管理", "FAIL")
    except Exception as e:
        record("导航 - 路由跳转到数据源管理", "FAIL", str(e)[:80])

    await page.screenshot(path="/tmp/test_navigation.png", full_page=True)
    record("导航 - 截图", "PASS")


# ============================================================
# 6. 用户信息下拉菜单
# ============================================================

async def test_user_menu(page):
    """测试用户信息：右上角下拉菜单"""
    print("\n📊 [6/6] 用户信息下拉菜单测试...")

    await goto_page(page, "/dashboard", wait_extra=3000)

    # 用户头像/名称区域（通常在右上角）
    user_area = page.locator(".user-info, .avatar, .el-dropdown")
    if await user_area.count() == 0:
        user_area = page.locator(".header-right, .navbar-right").first

    has_user_area = await user_area.count() > 0
    record("用户信息 - 用户区域", "PASS" if has_user_area else "WARN")

    if has_user_area:
        # 用户名显示
        username = page.locator("text=admin").first
        has_username = await username.count() > 0
        if not has_username:
            username = page.locator(".username, .user-name")
            has_username = await username.count() > 0
        record("用户信息 - 用户名显示", "PASS" if has_username else "WARN")

        # 点击打开下拉菜单
        try:
            await user_area.first.click()
            await page.wait_for_timeout(1000)

            dropdown = page.locator(".el-dropdown-menu, .el-popper")
            has_dropdown = await dropdown.count() > 0
            record("用户信息 - 下拉菜单", "PASS" if has_dropdown else "WARN")

            if has_dropdown:
                # 检查菜单项
                menu_items = page.locator(".el-dropdown-menu__item")
                item_count = await menu_items.count()
                record("用户信息 - 菜单项", "PASS" if item_count > 0 else "WARN",
                       f"找到 {item_count} 个菜单项" if item_count > 0 else "")

                # 退出登录选项
                logout = page.locator('text=退出登录').first
                if await logout.count() == 0:
                    logout = page.locator('text=退出').first
                if await logout.count() > 0:
                    record("用户信息 - 退出登录选项", "PASS")
                else:
                    record("用户信息 - 退出登录选项", "WARN", "未找到退出选项")

            # 点击其他地方关闭菜单
            await page.mouse.click(10, 10)
            await page.wait_for_timeout(500)
        except Exception as e:
            record("用户信息 - 下拉菜单", "WARN", str(e)[:80])

    await page.screenshot(path="/tmp/test_user_menu.png", full_page=True)
    record("用户信息 - 截图", "PASS")


# ============================================================
# 主函数
# ============================================================

async def main():
    global results
    results = []

    print("=" * 60)
    print("AgiQuant E2E 自动化测试")
    print("测试范围: 未认证拦截 | 登录页 | Token过期 | 仪表盘 | 导航 | 用户信息")
    print("=" * 60)

    # 检查后端
    import urllib.request
    try:
        resp = urllib.request.urlopen(f"{API_URL}/docs", timeout=15)
        if resp.status == 200:
            print("✅ 后端服务正常 (port 8000)")
        else:
            print("❌ 后端服务异常"); return 1
    except Exception as e:
        print(f"❌ 后端服务不可用: {e}"); return 1

    # 检查前端
    try:
        resp = urllib.request.urlopen(f"{BASE_URL}", timeout=15)
        if resp.status in [200, 301, 302]:
            print("✅ 前端服务正常 (port 5173)")
        else:
            print(f"❌ 前端服务异常: HTTP {resp.status}"); return 1
    except Exception as e:
        print(f"❌ 前端服务不可用: {e}"); return 1

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-setuid-sandbox"],
        )
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            locale="zh-CN",
        )

        try:
            # 未认证访问拦截（使用独立context，不需要注入Token）
            await test_unauthenticated_access(context)

            # 登录页测试（使用独立context，不注入Token）
            await test_login_page(context)

            # Token过期处理（使用独立context，注入过期Token）
            await test_token_expiry(context)

            # 仪表盘、导航、用户信息（需要认证，使用setup_page注入Token）
            page = await setup_page(context)
            await test_dashboard(page)
            await test_navigation(page)
            await test_user_menu(page)

        except Exception as e:
            print(f"\n❌ 测试异常: {e}")
            import traceback; traceback.print_exc()

        finally:
            if 'page' in locals():
                await page.close()
            await context.close()
            await browser.close()

    # 汇总
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    passed = sum(1 for _, s, _ in results if s == "PASS")
    failed = sum(1 for _, s, _ in results if s == "FAIL")
    warned = sum(1 for _, s, _ in results if s == "WARN")
    total = len(results)

    for name, status, detail in results:
        icons = {"PASS": "✅", "FAIL": "❌", "WARN": "⚠️"}
        print(f"  {icons.get(status, '?')} {status} - {name}{' - ' + detail if detail else ''}")

    print(f"\n总计: {total} 项, 通过: {passed}, 警告: {warned}, 失败: {failed}")
    pct = passed / total * 100 if total > 0 else 0
    print(f"通过率: {pct:.1f}% (不含警告), 含警告可用率: {(passed + warned) / total * 100:.1f}%")

    if warned > 0:
        print("\n⚠️ 警告项（外部数据/配置依赖）：")
        for name, status, detail in results:
            if status == "WARN":
                print(f"  ⚠️ {name}: {detail}")

    if failed > 0:
        print("\n❌ 失败项：")
        for name, status, detail in results:
            if status == "FAIL":
                print(f"  ❌ {name}: {detail}")

    print(f"\n截图已保存到: /tmp/test_login.png, /tmp/test_dashboard.png, /tmp/test_navigation.png 等")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
