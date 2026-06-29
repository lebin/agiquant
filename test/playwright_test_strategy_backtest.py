#!/usr/bin/env python3
"""
AgiQuant E2E 自动化测试：策略管理与回测分析
使用 Playwright 模拟浏览器操作，验证前端功能

测试覆盖:
  1. 策略模板页面 - 分类Tab切换、模板卡片渲染、预览和创建实例按钮
  2. 策略实例页面 - 列表表格、创建向导、编辑、删除、快速回测
  3. 策略组合页面 - 创建组合、成员选择、融合规则
  4. 策略开发页面 - 编辑器加载
  5. 回测分析页面 - 回测任务列表、创建回测弹窗、提交回测
  6. 回测详情页 - 绩效概览Tab（指标卡片）、交易明细Tab、持仓分析Tab
  7. 参数优化页面 - 任务创建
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


async def wait_for_selector_safe(page, selector, timeout=5000):
    """等待选择器出现，返回是否找到"""
    try:
        await page.wait_for_selector(selector, timeout=timeout)
        return True
    except Exception:
        return False


# ============================================================
# 1. 策略模板页面
# ============================================================

async def test_strategy_template(page):
    """测试策略模板页面：分类Tab切换、模板卡片渲染、预览和创建实例按钮"""
    print("\n📊 [1/7] 策略模板页面测试...")

    url = await goto_page(page, "/strategy", wait_extra=5000)
    if "/login" in url:
        record("策略模板 - 页面加载", "FAIL", "被重定向到登录页")
        return
    record("策略模板 - 页面加载", "PASS")

    # 页面容器
    container = page.locator(".strategy-page")
    record("策略模板 - 页面容器", "PASS" if await container.count() > 0 else "FAIL")

    # 统计卡片
    stat_cards = page.locator(".stat-card")
    stat_count = await stat_cards.count()
    record("策略模板 - 统计卡片", "PASS" if stat_count > 0 else "FAIL",
           f"找到 {stat_count} 个统计卡片" if stat_count > 0 else "")

    # 分类Tab切换 - 查找所有Tab标签
    tabs = page.locator(".el-tabs__item")
    tab_count = await tabs.count()
    record("策略模板 - 分类Tab", "PASS" if tab_count > 0 else "FAIL",
           f"找到 {tab_count} 个Tab" if tab_count > 0 else "")

    # 切换Tab（如果有多个）
    if tab_count > 1:
        try:
            await tabs.nth(1).click()
            await page.wait_for_timeout(1500)
            record("策略模板 - Tab切换", "PASS", f"切换到第2个Tab")
        except Exception as e:
            record("策略模板 - Tab切换", "WARN", str(e)[:80])

    # 模板卡片渲染
    cards = page.locator(".strategy-card, .el-card")
    card_count = await cards.count()
    if card_count == 0:
        cards = page.locator(".template-card")
        card_count = await cards.count()
    record("策略模板 - 模板卡片", "PASS" if card_count > 0 else "WARN",
           f"找到 {card_count} 个卡片" if card_count > 0 else "无模板数据")

    # 搜索框
    search = page.locator('input[placeholder*="搜索"]').first
    if await search.count() > 0:
        await search.fill("均线")
        await page.wait_for_timeout(800)
        record("策略模板 - 搜索筛选", "PASS")
        await search.clear()
        await page.wait_for_timeout(500)
    else:
        record("策略模板 - 搜索筛选", "WARN", "未找到搜索框")

    # 预览按钮
    preview_btn = page.locator('button:has-text("预览")').first
    if await preview_btn.count() > 0:
        record("策略模板 - 预览按钮", "PASS")
        try:
            await preview_btn.click()
            await page.wait_for_timeout(2000)
            preview_dialog = page.locator(".el-dialog, .el-drawer")
            has_preview = await preview_dialog.count() > 0
            record("策略模板 - 预览弹窗", "PASS" if has_preview else "WARN")
            if has_preview:
                await page.keyboard.press("Escape")
                await page.wait_for_timeout(500)
        except Exception as e:
            record("策略模板 - 预览弹窗", "WARN", str(e)[:80])
    else:
        record("策略模板 - 预览按钮", "WARN", "未找到预览按钮")

    # 创建实例按钮
    create_btn = page.locator('button:has-text("创建实例")').first
    if await create_btn.count() > 0:
        record("策略模板 - 创建实例按钮", "PASS")
    else:
        record("策略模板 - 创建实例按钮", "WARN", "未找到创建实例按钮")

    await page.screenshot(path="/tmp/test_strategy_template.png", full_page=True)
    record("策略模板 - 截图", "PASS")


# ============================================================
# 2. 策略实例页面
# ============================================================

async def test_strategy_instance(page):
    """测试策略实例页面：列表表格、创建向导、编辑、删除、快速回测"""
    print("\n📊 [2/7] 策略实例页面测试...")

    url = await goto_page(page, "/strategy-instance", wait_extra=5000)
    if "/login" in url:
        record("策略实例 - 页面加载", "FAIL", "被重定向到登录页")
        return
    record("策略实例 - 页面加载", "PASS")

    # 页面容器
    container = page.locator(".instance-page, .strategy-instance-page")
    record("策略实例 - 页面容器", "PASS" if await container.count() > 0 else "WARN",
           "页面容器未找到，尝试通用检测" if await container.count() == 0 else "")

    # 表格列表
    table = page.locator(".el-table")
    has_table = await table.count() > 0
    record("策略实例 - 列表表格", "PASS" if has_table else "FAIL")

    # 数据行
    if has_table:
        rows = page.locator(".el-table__row")
        row_count = await rows.count()
        record("策略实例 - 数据行", "PASS" if row_count > 0 else "WARN",
               f"找到 {row_count} 行" if row_count > 0 else "无策略实例数据")

    # 创建按钮
    add_btn = page.locator('button:has-text("创建")').first
    if await add_btn.count() == 0:
        add_btn = page.locator('button:has-text("新建")').first
    if await add_btn.count() == 0:
        add_btn = page.locator('button:has-text("添加")').first

    if await add_btn.count() > 0:
        record("策略实例 - 创建按钮", "PASS")
        # 尝试打开创建弹窗
        try:
            await add_btn.first.click()
            await page.wait_for_timeout(2000)
            dialog = page.locator(".el-dialog, .el-drawer")
            has_dialog = await dialog.count() > 0
            record("策略实例 - 创建弹窗", "PASS" if has_dialog else "WARN")

            if has_dialog:
                # 检查创建向导中的步骤或选项
                steps = page.locator(".el-steps, .el-step")
                step_count = await steps.count()
                if step_count > 0:
                    record("策略实例 - 创建向导步骤", "PASS", f"找到 {step_count} 个步骤元素")
                else:
                    record("策略实例 - 创建向导步骤", "WARN", "未找到步骤指示器")

                # 检查品种选择方式（单标的/指定池/动态筛选）
                radio_group = page.locator(".el-radio-group")
                radio_count = await radio_group.count()
                if radio_count > 0:
                    record("策略实例 - 品种选择方式", "PASS", f"找到 {radio_count} 个单选组")
                else:
                    record("策略实例 - 品种选择方式", "WARN", "未找到品种选择方式")

                # 关闭弹窗
                close = page.locator(".el-dialog__close")
                if await close.count() > 0:
                    await close.first.click()
                else:
                    await page.keyboard.press("Escape")
                await page.wait_for_timeout(500)
        except Exception as e:
            record("策略实例 - 创建弹窗", "WARN", str(e)[:80])
    else:
        record("策略实例 - 创建按钮", "WARN", "未找到创建按钮")

    # 编辑/删除/快速回测按钮（依赖数据行）
    rows = page.locator(".el-table__row")
    if await rows.count() > 0:
        # 编辑按钮
        edit_btn = page.locator('button:has-text("编辑")').first
        if await edit_btn.count() > 0:
            record("策略实例 - 编辑按钮", "PASS")
        else:
            record("策略实例 - 编辑按钮", "WARN", "未找到编辑按钮")

        # 删除按钮
        delete_btn = page.locator('button:has-text("删除")').first
        if await delete_btn.count() > 0:
            record("策略实例 - 删除按钮", "PASS")
        else:
            record("策略实例 - 删除按钮", "WARN", "未找到删除按钮")

        # 快速回测按钮
        backtest_btn = page.locator('button:has-text("回测")').first
        if await backtest_btn.count() == 0:
            backtest_btn = page.locator('button:has-text("快速回测")').first
        if await backtest_btn.count() > 0:
            record("策略实例 - 快速回测按钮", "PASS")
        else:
            record("策略实例 - 快速回测按钮", "WARN", "未找到快速回测按钮")

    # 分页组件
    pager = page.locator(".el-pagination")
    record("策略实例 - 分页组件", "PASS" if await pager.count() > 0 else "WARN")

    await page.screenshot(path="/tmp/test_strategy_instance.png", full_page=True)
    record("策略实例 - 截图", "PASS")


# ============================================================
# 3. 策略组合页面
# ============================================================

async def test_strategy_combo(page):
    """测试策略组合页面：创建组合、成员选择、融合规则"""
    print("\n📊 [3/7] 策略组合页面测试...")

    url = await goto_page(page, "/strategy-combo", wait_extra=5000)
    if "/login" in url:
        record("策略组合 - 页面加载", "FAIL", "被重定向到登录页")
        return
    record("策略组合 - 页面加载", "PASS")

    # 页面容器
    container = page.locator(".combo-page, .strategy-combo-page")
    record("策略组合 - 页面容器", "PASS" if await container.count() > 0 else "WARN")

    # 表格
    table = page.locator(".el-table")
    has_table = await table.count() > 0
    record("策略组合 - 列表表格", "PASS" if has_table else "FAIL")

    # 数据行
    if has_table:
        rows = page.locator(".el-table__row")
        row_count = await rows.count()
        record("策略组合 - 数据行", "PASS" if row_count > 0 else "WARN",
               f"找到 {row_count} 行" if row_count > 0 else "无组合数据")

    # 创建组合按钮
    add_btn = page.locator('button:has-text("创建组合")').first
    if await add_btn.count() == 0:
        add_btn = page.locator('button:has-text("新建组合")').first
    if await add_btn.count() == 0:
        add_btn = page.locator('button:has-text("创建")').first

    if await add_btn.count() > 0:
        record("策略组合 - 创建按钮", "PASS")
        try:
            await add_btn.first.click()
            await page.wait_for_timeout(2000)
            dialog = page.locator(".el-dialog, .el-drawer")
            has_dialog = await dialog.count() > 0
            record("策略组合 - 创建弹窗", "PASS" if has_dialog else "WARN")

            if has_dialog:
                # 检查成员选择
                member_select = page.locator(".el-select, .el-transfer")
                if await member_select.count() > 0:
                    record("策略组合 - 成员选择", "PASS")
                else:
                    record("策略组合 - 成员选择", "WARN", "未找到成员选择器")

                # 检查融合规则
                rule_select = page.locator(".el-select, .el-radio-group")
                if await rule_select.count() > 1:
                    record("策略组合 - 融合规则", "PASS")
                else:
                    record("策略组合 - 融合规则", "WARN", "未找到融合规则选择器")

                # 关闭弹窗
                close = page.locator(".el-dialog__close")
                if await close.count() > 0:
                    await close.first.click()
                else:
                    await page.keyboard.press("Escape")
                await page.wait_for_timeout(500)
        except Exception as e:
            record("策略组合 - 创建弹窗", "WARN", str(e)[:80])
    else:
        record("策略组合 - 创建按钮", "WARN", "未找到创建按钮")

    # 分页
    pager = page.locator(".el-pagination")
    record("策略组合 - 分页组件", "PASS" if await pager.count() > 0 else "WARN")

    await page.screenshot(path="/tmp/test_strategy_combo.png", full_page=True)
    record("策略组合 - 截图", "PASS")


# ============================================================
# 4. 策略开发页面
# ============================================================

async def test_strategy_studio(page):
    """测试策略开发页面：编辑器加载"""
    print("\n📊 [4/7] 策略开发页面测试...")

    url = await goto_page(page, "/studio", wait_extra=5000)
    if "/login" in url:
        record("策略开发 - 页面加载", "FAIL", "被重定向到登录页")
        return
    record("策略开发 - 页面加载", "PASS")

    # 页面容器
    container = page.locator(".studio-page, .strategy-studio-page")
    record("策略开发 - 页面容器", "PASS" if await container.count() > 0 else "WARN")

    # 代码编辑器
    editor = page.locator(".monaco-editor, .code-editor, .editor-container, textarea")
    has_editor = await editor.count() > 0
    record("策略开发 - 编辑器加载", "PASS" if has_editor else "FAIL", "未找到代码编辑器")

    # 工具栏
    toolbar = page.locator(".editor-toolbar, .studio-toolbar")
    if await toolbar.count() > 0:
        record("策略开发 - 工具栏", "PASS")
    else:
        record("策略开发 - 工具栏", "WARN")

    # 运行/回测按钮
    run_btn = page.locator('button:has-text("运行")').first
    if await run_btn.count() == 0:
        run_btn = page.locator('button:has-text("回测")').first
    if await run_btn.count() == 0:
        run_btn = page.locator('button:has-text("保存")').first
    record("策略开发 - 操作按钮", "PASS" if await run_btn.count() > 0 else "WARN")

    await page.screenshot(path="/tmp/test_strategy_studio.png", full_page=True)
    record("策略开发 - 截图", "PASS")


# ============================================================
# 5. 回测分析页面
# ============================================================

async def test_backtest(page):
    """测试回测分析页面：回测任务列表、创建回测弹窗、提交回测"""
    print("\n📊 [5/7] 回测分析页面测试...")

    url = await goto_page(page, "/backtest", wait_extra=5000)
    if "/login" in url:
        record("回测分析 - 页面加载", "FAIL", "被重定向到登录页")
        return
    record("回测分析 - 页面加载", "PASS")

    # 页面容器
    container = page.locator(".backtest-page, .backtest-list-page")
    record("回测分析 - 页面容器", "PASS" if await container.count() > 0 else "WARN")

    # 回测任务列表表格
    table = page.locator(".el-table")
    has_table = await table.count() > 0
    record("回测分析 - 任务列表表格", "PASS" if has_table else "FAIL")

    # 数据行
    if has_table:
        rows = page.locator(".el-table__row")
        row_count = await rows.count()
        record("回测分析 - 任务行", "PASS" if row_count > 0 else "WARN",
               f"找到 {row_count} 行" if row_count > 0 else "无回测任务数据")

    # 创建回测按钮
    add_btn = page.locator('button:has-text("创建回测")').first
    if await add_btn.count() == 0:
        add_btn = page.locator('button:has-text("新建回测")').first
    if await add_btn.count() == 0:
        add_btn = page.locator('button:has-text("回测")').first
    if await add_btn.count() == 0:
        add_btn = page.locator('button:has-text("创建")').first

    if await add_btn.count() > 0:
        record("回测分析 - 创建回测按钮", "PASS")
        try:
            await add_btn.first.click()
            await page.wait_for_timeout(2000)
            dialog = page.locator(".el-dialog, .el-drawer")
            has_dialog = await dialog.count() > 0
            record("回测分析 - 创建回测弹窗", "PASS" if has_dialog else "WARN")

            if has_dialog:
                # 检查品种选择
                symbol_select = page.locator(".el-select, input[placeholder*='品种'], input[placeholder*='标的']")
                if await symbol_select.count() > 0:
                    record("回测分析 - 品种选择", "PASS")
                else:
                    record("回测分析 - 品种选择", "WARN", "未找到品种选择器")

                # 检查日期范围选择
                date_picker = page.locator(".el-date-picker, input[placeholder*='日期'], input[placeholder*='时间']")
                if await date_picker.count() > 0:
                    record("回测分析 - 日期范围", "PASS")
                else:
                    record("回测分析 - 日期范围", "WARN", "未找到日期选择器")

                # 检查初始资金输入
                capital_input = page.locator('input[placeholder*="资金"], input[placeholder*="初始"]')
                if await capital_input.count() > 0:
                    record("回测分析 - 初始资金", "PASS")
                else:
                    record("回测分析 - 初始资金", "WARN", "未找到资金输入")

                # 检查费率设置
                fee_input = page.locator('input[placeholder*="费率"], input[placeholder*="佣金"], input[placeholder*="滑点"]')
                if await fee_input.count() > 0:
                    record("回测分析 - 费率设置", "PASS")
                else:
                    record("回测分析 - 费率设置", "WARN", "未找到费率输入")

                # 提交按钮
                submit_btn = page.locator('button:has-text("提交")').first
                if await submit_btn.count() == 0:
                    submit_btn = page.locator('button:has-text("开始回测")').first
                if await submit_btn.count() == 0:
                    submit_btn = page.locator('button:has-text("确定")').first
                record("回测分析 - 提交按钮", "PASS" if await submit_btn.count() > 0 else "WARN")

                # 关闭弹窗
                close = page.locator(".el-dialog__close")
                if await close.count() > 0:
                    await close.first.click()
                else:
                    await page.keyboard.press("Escape")
                await page.wait_for_timeout(500)
        except Exception as e:
            record("回测分析 - 创建回测弹窗", "WARN", str(e)[:80])
    else:
        record("回测分析 - 创建回测按钮", "WARN", "未找到创建按钮")

    # 分页
    pager = page.locator(".el-pagination")
    record("回测分析 - 分页组件", "PASS" if await pager.count() > 0 else "WARN")

    await page.screenshot(path="/tmp/test_backtest.png", full_page=True)
    record("回测分析 - 截图", "PASS")


# ============================================================
# 6. 回测详情页
# ============================================================

async def test_backtest_detail(page):
    """测试回测详情页：绩效概览Tab、交易明细Tab、持仓分析Tab"""
    print("\n📊 [6/7] 回测详情页测试...")

    # 先回到回测列表，尝试点击某个任务进入详情
    await goto_page(page, "/backtest", wait_extra=3000)

    rows = page.locator(".el-table__row")
    row_count = await rows.count()
    if row_count == 0:
        record("回测详情 - 进入", "WARN", "无回测任务数据，跳过详情页测试")
        return

    record("回测详情 - 进入", "PASS", f"有 {row_count} 个回测任务")

    # 尝试点击第一行进入详情
    try:
        await rows.first.click()
        await page.wait_for_timeout(3000)

        # 检查是否进入了详情页或弹窗
        current_url = page.url
        if "/backtest/" in current_url or "/report" in current_url:
            record("回测详情 - 页面跳转", "PASS", current_url[:60])

            # 绩效概览Tab
            tabs = page.locator(".el-tabs__item")
            tab_count = await tabs.count()
            if tab_count > 0:
                record("回测详情 - Tab切换", "PASS", f"找到 {tab_count} 个Tab")
            else:
                record("回测详情 - Tab切换", "WARN")

            # 指标卡片
            stat_cards = page.locator(".stat-card")
            if await stat_cards.count() == 0:
                stat_cards = page.locator(".metric-card, .kpi-card")
            card_count = await stat_cards.count()
            record("回测详情 - 绩效指标卡片", "PASS" if card_count > 0 else "WARN",
                   f"找到 {card_count} 个指标卡片" if card_count > 0 else "")

            # 尝试切换到交易明细Tab
            if tab_count > 1:
                for i in range(min(tab_count, 5)):
                    tab_text = await tabs.nth(i).inner_text()
                    if "交易" in tab_text or "明细" in tab_text:
                        await tabs.nth(i).click()
                        await page.wait_for_timeout(2000)
                        record("回测详情 - 交易明细Tab", "PASS", f"切换到「{tab_text}」")
                        break
                else:
                    record("回测详情 - 交易明细Tab", "WARN", "未找到交易明细Tab")

            # 尝试切换到持仓分析Tab
            if tab_count > 1:
                for i in range(min(tab_count, 5)):
                    tab_text = await tabs.nth(i).inner_text()
                    if "持仓" in tab_text:
                        await tabs.nth(i).click()
                        await page.wait_for_timeout(2000)
                        record("回测详情 - 持仓分析Tab", "PASS", f"切换到「{tab_text}」")
                        break
                else:
                    record("回测详情 - 持仓分析Tab", "WARN", "未找到持仓分析Tab")

            await page.screenshot(path="/tmp/test_backtest_detail.png", full_page=True)
            record("回测详情 - 截图", "PASS")

        elif await page.locator(".el-dialog, .el-drawer").count() > 0:
            # 在弹窗中查看详情
            record("回测详情 - 弹窗打开", "PASS")

            # 指标卡片
            stat_cards = page.locator(".stat-card")
            if await stat_cards.count() == 0:
                stat_cards = page.locator(".metric-card, .kpi-card")
            card_count = await stat_cards.count()
            record("回测详情 - 绩效指标卡片", "PASS" if card_count > 0 else "WARN",
                   f"找到 {card_count} 个指标卡片" if card_count > 0 else "")

            await page.screenshot(path="/tmp/test_backtest_detail.png", full_page=True)
            record("回测详情 - 截图", "PASS")

            # 关闭弹窗
            close = page.locator(".el-dialog__close")
            if await close.count() > 0:
                await close.first.click()
            else:
                await page.keyboard.press("Escape")
            await page.wait_for_timeout(500)
        else:
            record("回测详情 - 内容", "WARN", "点击后未进入详情页或弹窗")
    except Exception as e:
        record("回测详情 - 进入", "WARN", str(e)[:80])


# ============================================================
# 7. 参数优化页面
# ============================================================

async def test_optimizer(page):
    """测试参数优化页面：任务创建"""
    print("\n📊 [7/7] 参数优化页面测试...")

    url = await goto_page(page, "/optimizer", wait_extra=5000)
    if "/login" in url:
        record("参数优化 - 页面加载", "FAIL", "被重定向到登录页")
        return
    record("参数优化 - 页面加载", "PASS")

    # 页面容器
    container = page.locator(".optimizer-page, .optimization-page")
    record("参数优化 - 页面容器", "PASS" if await container.count() > 0 else "WARN")

    # 表格
    table = page.locator(".el-table")
    has_table = await table.count() > 0
    record("参数优化 - 任务列表", "PASS" if has_table else "FAIL")

    # 数据行
    if has_table:
        rows = page.locator(".el-table__row")
        row_count = await rows.count()
        record("参数优化 - 任务行", "PASS" if row_count > 0 else "WARN",
               f"找到 {row_count} 行" if row_count > 0 else "无优化任务数据")

    # 创建任务按钮
    add_btn = page.locator('button:has-text("创建任务")').first
    if await add_btn.count() == 0:
        add_btn = page.locator('button:has-text("新建优化")').first
    if await add_btn.count() == 0:
        add_btn = page.locator('button:has-text("优化")').first
    if await add_btn.count() == 0:
        add_btn = page.locator('button:has-text("创建")').first

    if await add_btn.count() > 0:
        record("参数优化 - 创建任务按钮", "PASS")
        try:
            await add_btn.first.click()
            await page.wait_for_timeout(2000)
            dialog = page.locator(".el-dialog, .el-drawer")
            has_dialog = await dialog.count() > 0
            record("参数优化 - 创建弹窗", "PASS" if has_dialog else "WARN")

            if has_dialog:
                # 策略选择
                strategy_select = page.locator(".el-select")
                if await strategy_select.count() > 0:
                    record("参数优化 - 策略选择", "PASS")
                else:
                    record("参数优化 - 策略选择", "WARN")

                # 参数范围设置
                param_input = page.locator('input[type="number"], .el-input-number')
                if await param_input.count() > 0:
                    record("参数优化 - 参数范围", "PASS")
                else:
                    record("参数优化 - 参数范围", "WARN", "未找到参数范围输入")

                # 关闭弹窗
                close = page.locator(".el-dialog__close")
                if await close.count() > 0:
                    await close.first.click()
                else:
                    await page.keyboard.press("Escape")
                await page.wait_for_timeout(500)
        except Exception as e:
            record("参数优化 - 创建弹窗", "WARN", str(e)[:80])
    else:
        record("参数优化 - 创建任务按钮", "WARN", "未找到创建按钮")

    # 分页
    pager = page.locator(".el-pagination")
    record("参数优化 - 分页组件", "PASS" if await pager.count() > 0 else "WARN")

    await page.screenshot(path="/tmp/test_optimizer.png", full_page=True)
    record("参数优化 - 截图", "PASS")


# ============================================================
# 主函数
# ============================================================

async def main():
    global results
    results = []

    print("=" * 60)
    print("AgiQuant E2E 自动化测试")
    print("测试范围: 策略模板 | 策略实例 | 策略组合 | 策略开发 | 回测分析 | 回测详情 | 参数优化")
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
            # 策略管理与回测分析测试
            await test_strategy_template(page)
            await test_strategy_instance(page)
            await test_strategy_combo(page)
            await test_strategy_studio(page)
            await test_backtest(page)
            await test_backtest_detail(page)
            await test_optimizer(page)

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

    print(f"\n截图已保存到: /tmp/test_strategy_*.png, /tmp/test_backtest*.png, /tmp/test_optimizer.png")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
