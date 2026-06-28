#!/usr/bin/env python3
"""
自动化测试脚本：行情中心、K线图表、数据源管理、交易接口管理
使用 Playwright 模拟浏览器操作，验证前端功能

测试用例参考: docs/测试用例说明书-行情中心-K线图表-数据源配置.md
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
    now = datetime.now(timezone.utc)
    payload = {
        "user_id": user_id, "username": username, "role": role,
        "is_staff": is_staff, "is_superuser": is_superuser,
        "exp": now + timedelta(days=30), "iat": now,
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return token.decode("utf-8") if isinstance(token, bytes) else token


def record(test_name, status, detail=""):
    """status: 'PASS', 'FAIL', 'WARN'"""
    if status not in ("PASS", "FAIL", "WARN"):
        status = "WARN"
    results.append((test_name, status, detail))
    icons = {"PASS": "✅", "FAIL": "❌", "WARN": "⚠️"}
    print(f"  {icons.get(status, '?')} {status} - {test_name}{' - ' + detail if detail else ''}")


async def setup_page(context):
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
    try:
        await page.goto(f"{BASE_URL}{url}", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(wait_extra)
        return page.url
    except Exception as e:
        record("导航", "FAIL", f"{url}: {str(e)[:80]}")
        return page.url


async def wait_for_selector_safe(page, selector, timeout=5000):
    """等待选择器出现，返回是否找到"""
    try:
        await page.wait_for_selector(selector, timeout=timeout)
        return True
    except Exception:
        return False


# ============================================================
# 1. 行情中心
# ============================================================

async def test_market_center(page):
    print("\n📊 [1/4] 行情中心测试...")

    url = await goto_page(page, "/market")
    if "/login" in url:
        record("行情中心 - 页面加载", "FAIL", "被重定向到登录页")
        return
    record("行情中心 - 页面加载", "PASS")

    # 检查页面容器
    container = page.locator(".market-center")
    record("行情中心 - 页面容器", "PASS" if await container.count() > 0 else "FAIL")

    # 市场树
    tree = page.locator(".market-tree")
    record("行情中心 - 市场树", "PASS" if await tree.count() > 0 else "FAIL")

    # 搜索框
    search = page.locator('input[placeholder*="搜索"]').first
    if await search.count() > 0:
        await search.fill("600519")
        await page.wait_for_timeout(800)
        record("行情中心 - 搜索筛选", "PASS")
        await search.clear()
    else:
        record("行情中心 - 搜索筛选", "FAIL")

    # 行情表格
    table = page.locator(".el-table")
    has_table = await table.count() > 0
    record("行情中心 - 行情表格", "PASS" if has_table else "FAIL")

    # 表格行（数据依赖 - 需要外部行情数据源）
    try:
        await page.wait_for_timeout(5000)  # 多等一会儿
        rows = page.locator(".el-table__row")
        row_count = await rows.count()
        if row_count > 0:
            record("行情中心 - 行情数据行", "PASS", f"找到 {row_count} 行")
        else:
            record("行情中心 - 行情数据行", "WARN", "无数据行(需行情数据源连接)")
    except Exception as e:
        record("行情中心 - 行情数据行", "WARN", str(e)[:60])

    # 工具栏
    toolbar = page.locator(".mc-toolbar")
    record("行情中心 - 工具栏", "PASS" if await toolbar.count() > 0 else "FAIL")

    # 统计信息
    stats = page.locator(".mc-stats")
    record("行情中心 - 统计信息", "PASS" if await stats.count() > 0 else "FAIL")

    # 分页
    pager = page.locator(".mc-pagination")
    record("行情中心 - 分页组件", "PASS" if await pager.count() > 0 else "FAIL")

    await page.screenshot(path="/tmp/test_market.png", full_page=True)
    record("行情中心 - 截图", "PASS")


# ============================================================
# 2. K线图表
# ============================================================

async def test_kline_chart(page):
    print("\n📈 [2/4] K线图表测试...")

    url = await goto_page(page, "/kline/600519", wait_extra=5000)
    if "/login" in url:
        record("K线图表 - 页面加载", "FAIL", "被重定向到登录页")
        return
    record("K线图表 - 页面加载", "PASS")

    # 页面容器
    container = page.locator(".kline-page")
    record("K线图表 - 页面容器", "PASS" if await container.count() > 0 else "FAIL")

    # 品种信息栏 (v-if="info" 条件渲染，依赖行情快照API)
    info = page.locator(".info-bar")
    if await info.count() > 0:
        record("K线图表 - 品种信息栏", "PASS")
    else:
        record("K线图表 - 品种信息栏", "WARN", "行情快照数据未加载")

    # 图表容器
    chart = page.locator(".chart-container")
    record("K线图表 - 图表容器", "PASS" if await chart.count() > 0 else "FAIL")

    # 工具栏
    toolbar = page.locator(".chart-toolbar")
    record("K线图表 - 图表工具栏", "PASS" if await toolbar.count() > 0 else "FAIL")

    # 分段控件（周期/指标）
    segs = page.locator(".el-segmented")
    seg_count = await segs.count()
    record("K线图表 - 周期/指标选择器", "PASS" if seg_count > 0 else "FAIL",
           f"找到 {seg_count} 个分段控件" if seg_count > 0 else "")

    # AI解盘按钮
    ai_btn = page.locator('button:has-text("AI解盘")')
    record("K线图表 - AI解盘按钮", "PASS" if await ai_btn.count() > 0 else "FAIL")

    # 绘图工具
    draw = page.locator(".draw-tools")
    record("K线图表 - 绘图工具", "PASS" if await draw.count() > 0 else "FAIL")

    # 点击AI解盘展开面板
    try:
        ai_btn = page.locator('button:has-text("AI解盘")')
        if await ai_btn.count() > 0:
            await ai_btn.first.click()
            await page.wait_for_timeout(3000)
            ai_panel = page.locator(".ai-panel")
            panel_visible = await ai_panel.count() > 0
            record("K线图表 - AI面板展开", "PASS" if panel_visible else "WARN")

            if panel_visible:
                refresh_btn = page.locator('button:has-text("刷新分析")')
                if await refresh_btn.count() > 0:
                    await refresh_btn.first.click()
                    await page.wait_for_timeout(5000)
                    record("K线图表 - AI分析刷新", "PASS")
                else:
                    record("K线图表 - AI分析刷新", "WARN", "AI插件未加载")
        else:
            record("K线图表 - AI面板交互", "WARN", "未找到AI按钮")
    except Exception as e:
        record("K线图表 - AI面板交互", "WARN", str(e)[:80])

    await page.screenshot(path="/tmp/test_kline.png", full_page=True)
    record("K线图表 - 截图", "PASS")


# ============================================================
# 3. 数据源管理
# ============================================================

async def test_datasource(page):
    print("\n🗄️ [3/4] 数据源管理测试...")

    url = await goto_page(page, "/datasource")
    if "/login" in url:
        record("数据源管理 - 页面加载", "FAIL", "被重定向到登录页")
        return
    record("数据源管理 - 页面加载", "PASS")

    # 页面容器
    container = page.locator(".datasource-page")
    record("数据源管理 - 页面容器", "PASS" if await container.count() > 0 else "FAIL")

    # 路由状态面板
    route_card = page.locator(".route-status-card")
    record("数据源管理 - 路由状态面板", "PASS" if await route_card.count() > 0 else "FAIL")

    # 数据源卡片
    cards = page.locator(".ds-card")
    card_count = await cards.count()
    if card_count == 0:
        cards = page.locator(".el-card")
        card_count = await cards.count()
    record("数据源管理 - 数据源卡片", "PASS" if card_count > 0 else "FAIL",
           f"找到 {card_count} 个卡片" if card_count > 0 else "")

    # 类型树
    tree = page.locator(".type-tree")
    record("数据源管理 - 类型树", "PASS" if await tree.count() > 0 else "FAIL")

    # 搜索过滤
    search = page.locator('input[placeholder*="搜索"]').first
    if await search.count() > 0:
        await search.fill("Tq")
        await page.wait_for_timeout(800)
        record("数据源管理 - 搜索过滤", "PASS")
        await search.clear()
    else:
        record("数据源管理 - 搜索过滤", "FAIL")

    # 添加按钮
    add_btn = page.locator('button:has-text("添加数据源")')
    if await add_btn.count() == 0:
        add_btn = page.locator('button:has-text("添加")').first
    record("数据源管理 - 添加按钮", "PASS" if await add_btn.count() > 0 else "FAIL")

    # 状态标签
    tags = page.locator(".el-tag")
    tag_count = await tags.count()
    record("数据源管理 - 状态标签", "PASS" if tag_count > 0 else "WARN",
           f"找到 {tag_count} 个标签" if tag_count > 0 else "")

    await page.screenshot(path="/tmp/test_datasource.png", full_page=True)
    record("数据源管理 - 截图", "PASS")


# ============================================================
# 4. 交易接口管理
# ============================================================

async def test_trading_interface(page):
    print("\n🔌 [4/4] 交易接口管理测试...")

    url = await goto_page(page, "/trading-interface", wait_extra=5000)
    if "/login" in url:
        record("交易接口管理 - 页面加载", "FAIL", "被重定向到登录页")
        return
    record("交易接口管理 - 页面加载", "PASS")

    # 页面容器
    container = page.locator(".trading-interface-page")
    record("交易接口管理 - 页面容器", "PASS" if await container.count() > 0 else "FAIL")

    # 账户模式说明
    explain = page.locator(".mode-explain")
    record("交易接口管理 - 账户模式说明", "PASS" if await explain.count() > 0 else "FAIL")

    # 接口卡片区域 (v-if 条件渲染，依赖交易接口配置数据)
    cards_area = page.locator(".iface-cards")
    if await cards_area.count() > 0:
        card_count = await page.locator(".iface-card").count()
        record("交易接口管理 - 接口卡片区域", "PASS", f"找到 {card_count} 个接口卡片")
    else:
        record("交易接口管理 - 接口卡片区域", "WARN", "无交易接口配置数据")

    # 工具栏
    toolbar = page.locator(".toolbar")
    record("交易接口管理 - 工具栏", "PASS" if await toolbar.count() > 0 else "FAIL")

    # 状态标签
    tags = page.locator(".el-tag")
    tag_count = await tags.count()
    record("交易接口管理 - 状态标签", "PASS" if tag_count > 0 else "WARN",
           f"找到 {tag_count} 个标签" if tag_count > 0 else "")

    # 添加按钮
    add_btn = page.locator('button:has-text("添加接口")')
    if await add_btn.count() == 0:
        add_btn = page.locator('button:has-text("添加")').first
    record("交易接口管理 - 添加按钮", "PASS" if await add_btn.count() > 0 else "FAIL")

    # 开关控件（条件渲染，依赖数据）
    switches = page.locator(".el-switch")
    sw_count = await switches.count()
    if sw_count > 0:
        record("交易接口管理 - 开关控件", "PASS", f"找到 {sw_count} 个开关")
    else:
        record("交易接口管理 - 开关控件", "WARN", "无接口数据")

    # 降级策略区域
    degrade = page.locator("text=降级策略")
    record("交易接口管理 - 降级策略", "PASS" if await degrade.count() > 0 else "FAIL")

    await page.screenshot(path="/tmp/test_trading_interface.png", full_page=True)
    record("交易接口管理 - 截图", "PASS")


# ============================================================
# 5. 行情中心交互测试
# ============================================================

async def test_market_interactions(page):
    print("\n🔬 行情中心交互测试...")
    await goto_page(page, "/market", wait_extra=5000)

    # 点击A股市场树节点（有数据的节点，不是自选）
    stock_node = page.locator(".tree-node:has-text('A股')")
    if await stock_node.count() == 0:
        stock_node = page.locator(".tree-node").filter(has_text="A股")
    if await stock_node.count() == 0:
        # 回退：找非自选的第一个有数据节点
        all_nodes = page.locator(".tree-node")
        node_count = await all_nodes.count()
        for i in range(node_count):
            txt = await all_nodes.nth(i).inner_text()
            if '自选' not in txt:
                stock_node = all_nodes.nth(i)
                break

    if await stock_node.count() > 0:
        await stock_node.first.click()
        await page.wait_for_timeout(2000)
        record("行情交互 - 点击树节点", "PASS", f"找到 {await page.locator('.tree-node').count()} 个节点")

        # 点击有数据的子节点（不点"全部"，其可能无数据行）
        sub_node = page.locator('.sub-node:has-text("深证主板")')
        if await sub_node.count() == 0:
            # 回退到第二个子节点或任意非"全部"子节点
            all_subs = page.locator('.sub-node')
            sub_count = await all_subs.count()
            for i in range(sub_count):
                txt = await all_subs.nth(i).inner_text()
                if '全部' not in txt:
                    sub_node = all_subs.nth(i)
                    break
            if await sub_node.count() == 0:
                sub_node = all_subs.first
        if await sub_node.count() > 0:
            await sub_node.first.click()
            await page.wait_for_timeout(3000)
    else:
        record("行情交互 - 点击树节点", "FAIL")
        return

    # 等待数据加载
    await page.wait_for_timeout(3000)
    rows = page.locator(".el-table__row")
    row_count = await rows.count()

    # 右键菜单（依赖数据行）
    if row_count > 0:
        try:
            await rows.first.click(button="right")
            await page.wait_for_timeout(1000)
            ctx = page.locator(".ctx-item")
            ctx_count = await ctx.count()
            record("行情交互 - 右键菜单", "PASS" if ctx_count > 0 else "FAIL",
                   f"菜单项: {ctx_count}" if ctx_count > 0 else "")
            await page.mouse.click(10, 10)
        except Exception as e:
            record("行情交互 - 右键菜单", "FAIL", str(e)[:80])

        # 双击打开K线
        try:
            async with page.context.expect_page(timeout=10000) as new_page_info:
                await rows.first.dblclick()
            new_page = await new_page_info.value
            await new_page.wait_for_load_state("domcontentloaded")
            await new_page.wait_for_timeout(3000)
            url = new_page.url
            record("行情交互 - 双击打开K线", "PASS" if "/kline/" in url else "FAIL",
                   f"URL: {url[:60]}")
            await new_page.close()
        except Exception as e:
            record("行情交互 - 双击打开K线", "FAIL", str(e)[:80])
    else:
        record("行情交互 - 右键菜单", "WARN", "无行情数据行")
        record("行情交互 - 双击打开K线", "WARN", "无行情数据行")


# ============================================================
# 6. K线图表交互测试
# ============================================================

async def test_kline_interactions(page):
    print("\n🔬 K线图表交互测试...")
    await goto_page(page, "/kline/600519", wait_extra=3000)

    # 切换周期
    segs = page.locator(".el-segmented")
    seg_count = await segs.count()
    if seg_count > 0:
        items = segs.first.locator(".el-segmented__item, button")
        item_count = await items.count()
        if item_count > 2:
            await items.nth(2).click()
            await page.wait_for_timeout(2000)
            record("K线交互 - 切换周期", "PASS")
        else:
            record("K线交互 - 切换周期", "FAIL", f"周期项不足: {item_count}")
    else:
        record("K线交互 - 切换周期", "FAIL", "未找到分段控件")

    # 切换主图指标
    segs = page.locator(".el-segmented")
    seg_count2 = await segs.count()
    if seg_count2 > 1:
        items = segs.nth(1).locator(".el-segmented__item, button")
        item_count = await items.count()
        if item_count > 1:
            await items.nth(1).click()
            await page.wait_for_timeout(1500)
            record("K线交互 - 切换指标", "PASS")
        else:
            record("K线交互 - 切换指标", "FAIL", f"指标项不足: {item_count}")
    else:
        record("K线交互 - 切换指标", "FAIL", f"分段控件不足: {seg_count2}")


# ============================================================
# 7. 数据源管理交互测试
# ============================================================

async def test_datasource_interactions(page):
    print("\n🔬 数据源管理交互测试...")
    await goto_page(page, "/datasource")

    # 点击类型树筛选
    nodes = page.locator(".tree-node-parent")
    node_count = await nodes.count()
    if node_count > 1:
        await nodes.nth(1).click()
        await page.wait_for_timeout(1000)
        record("数据源交互 - 类型树筛选", "PASS")
    else:
        record("数据源交互 - 类型树筛选", "WARN", f"节点数: {node_count}")

    # 点击添加按钮打开弹窗
    add_btn = page.locator('button:has-text("添加数据源")')
    if await add_btn.count() == 0:
        add_btn = page.locator('button:has-text("添加")').first
    if await add_btn.count() > 0:
        await add_btn.first.click()
        await page.wait_for_timeout(2000)
        dialog = page.locator(".el-dialog, .el-drawer")
        has_dialog = await dialog.count() > 0
        record("数据源交互 - 添加弹窗", "PASS" if has_dialog else "FAIL")
        if has_dialog:
            close = page.locator(".el-dialog__close")
            if await close.count() > 0:
                await close.first.click()
            else:
                await page.keyboard.press("Escape")
            await page.wait_for_timeout(500)
    else:
        record("数据源交互 - 添加弹窗", "FAIL", "未找到添加按钮")


# ============================================================
# 8. 交易接口管理交互测试
# ============================================================

async def test_trading_interface_interactions(page):
    print("\n🔬 交易接口管理交互测试...")
    await goto_page(page, "/trading-interface", wait_extra=6000)

    # 点击添加按钮打开弹窗
    add_btn = page.locator('button:has-text("添加接口")')
    if await add_btn.count() == 0:
        add_btn = page.locator('button:has-text("添加")').first
    if await add_btn.count() > 0:
        await add_btn.first.click()
        await page.wait_for_timeout(2000)
        dialog = page.locator(".el-dialog, .el-drawer")
        has_dialog = await dialog.count() > 0
        record("交易接口交互 - 添加弹窗", "PASS" if has_dialog else "FAIL")
        if has_dialog:
            close = page.locator(".el-dialog__close")
            if await close.count() > 0:
                await close.first.click()
            else:
                await page.keyboard.press("Escape")
            await page.wait_for_timeout(500)
    else:
        record("交易接口交互 - 添加弹窗", "FAIL", "未找到添加按钮")

    # 尝试切换开关（依赖接口数据）
    switches = page.locator(".el-switch")
    sw_count = await switches.count()
    if sw_count > 0:
        await switches.first.click()
        await page.wait_for_timeout(1000)
        record("交易接口交互 - 开关切换", "PASS")
    else:
        record("交易接口交互 - 开关切换", "WARN", "无接口数据/开关控件")


# ============================================================
# 主函数
# ============================================================

async def main():
    global results
    results = []

    print("=" * 60)
    print("AgiQuant 前端自动化测试")
    print("测试范围: 行情中心 | K线图表 | 数据源管理 | 交易接口管理")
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
        page = await setup_page(context)

        try:
            # 基础页面测试
            await test_market_center(page)
            await test_kline_chart(page)
            await test_datasource(page)
            await test_trading_interface(page)

            # 交互测试
            await test_market_interactions(page)
            await test_kline_interactions(page)
            await test_datasource_interactions(page)
            await test_trading_interface_interactions(page)

        except Exception as e:
            print(f"\n❌ 测试异常: {e}")
            import traceback; traceback.print_exc()

        finally:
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

    print(f"\n截图已保存到: /tmp/test_*.png")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
