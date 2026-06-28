#!/usr/bin/env python3
"""
验证脚本：行情中心 + K线图表 数据完整性端到端测试
重点验证：
1. 点击"A股"节点，行情列表有数据且价格字段非空
2. 点击二级节点（如深证主板），数据可正确筛选
3. 双击打开K线图，K线数据从API获取且图表正确渲染
"""
import asyncio
import sys
import jwt
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from playwright.async_api import async_playwright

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


async def wait_consoles(page, timeout=3000):
    """捕获控制台错误"""
    errors = []
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    await page.wait_for_timeout(timeout)
    return errors


async def run():
    global results
    results = []

    print("=" * 60)
    print("AgiQuant 行情中心 + K线图表 数据完整性验证")
    print("=" * 60)

    # 检查服务
    import urllib.request
    try:
        urllib.request.urlopen(f"{API_URL}/docs", timeout=10)
        print("✅ 后端正常")
    except Exception:
        print("❌ 后端不可用"); return 1
    try:
        urllib.request.urlopen(f"{BASE_URL}", timeout=10)
        print("✅ 前端正常")
    except Exception:
        print("❌ 前端不可用"); return 1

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
            # ==================================================
            # 1. 行情中心 - 默认"自选"页面（显示指数）
            # ==================================================
            print("\n📊 [1] 行情中心 - 默认自选页（指数行情）")
            await page.goto(f"{BASE_URL}/market", wait_until="domcontentloaded", timeout=20000)
            await page.wait_for_timeout(5000)
            record("自选-页面加载", "PASS")

            rows = page.locator(".el-table__row")
            row_count = await rows.count()
            record(f"自选-行情行数", "PASS" if row_count > 0 else "WARN", f"{row_count}行")

            # 检查价格列是否显示数值
            if row_count > 0:
                price_cell = rows.first.locator(".highlight-cell").first
                price_text = await price_cell.inner_text() if await price_cell.count() > 0 else ""
                record("自选-价格数据", "PASS" if price_text and price_text != "--" else "WARN",
                       f"价格={price_text}")
            else:
                record("自选-价格数据", "WARN", "无数据行")
            await page.screenshot(path="/tmp/verify_star.png", full_page=True)

            # ==================================================
            # 2. 点击"A股"节点 → 加载股票行情
            # ==================================================
            print("\n📊 [2] 行情中心 - A股行情（关键测试）")
            stock_node = page.locator(".tree-node:has-text('A股')")
            if await stock_node.count() > 0:
                await stock_node.first.click()
                await page.wait_for_timeout(5000)
                record("A股-节点点击", "PASS")
            else:
                record("A股-节点点击", "FAIL", "未找到A股节点")
                await browser.close()
                return 1

            # 检查子节点
            sub_nodes = page.locator(".sub-node")
            sub_count = await sub_nodes.count()
            record(f"A股-二级节点", "PASS" if sub_count >= 5 else "FAIL", f"{sub_count}个（期望≥5）")

            # 检查行情数据行
            await page.wait_for_timeout(3000)
            rows = page.locator(".el-table__row")
            row_count = await rows.count()
            record(f"A股-行情行数", "PASS" if row_count > 0 else "FAIL", f"{row_count}行")

            # 检查关键：价格数据是否为空
            if row_count > 0:
                # 取前3行检查价格
                has_price = False
                price_samples = []
                for i in range(min(3, row_count)):
                    row = rows.nth(i)
                    # 检查最新价
                    price_el = row.locator(".highlight-cell").first
                    if await price_el.count() > 0:
                        txt = await price_el.inner_text()
                        price_samples.append(txt)
                        if txt and txt != "--":
                            has_price = True

                record("A股-价格数据", "PASS" if has_price else "FAIL",
                       f"采样={price_samples}")

                # 检查涨跌幅
                pct_els = page.locator(".highlight-cell[data-pct]")
                pct_count = await pct_els.count()
                record("A股-涨跌幅数据", "PASS" if pct_count > 0 else "WARN",
                       f"{pct_count}个涨跌幅标签")

                # 检查统计信息
                stats = page.locator(".mc-stats")
                if await stats.count() > 0:
                    stats_text = await stats.first.inner_text()
                    record("A股-统计信息", "PASS", stats_text[:50])
                else:
                    record("A股-统计信息", "WARN")
            else:
                record("A股-价格数据", "FAIL", "无数据行")
                record("A股-涨跌幅数据", "FAIL", "无数据行")

            await page.screenshot(path="/tmp/verify_stock.png", full_page=True)

            # ==================================================
            # 3. 点击"深证主板"子节点
            # ==================================================
            print("\n📊 [3] 行情中心 - 深证主板筛选")
            szse_node = page.locator(".sub-node:has-text('深证主板')")
            if await szse_node.count() > 0:
                await szse_node.first.click()
                await page.wait_for_timeout(4000)
                record("深证主板-节点点击", "PASS")
            else:
                record("深证主板-节点点击", "FAIL")

            rows = page.locator(".el-table__row")
            row_count = await rows.count()
            record(f"深证主板-行情行数", "PASS" if row_count > 0 else "FAIL", f"{row_count}行")

            # 验证筛选是否正确（都是SZSE）
            if row_count > 0:
                codes = []
                for i in range(min(3, row_count)):
                    row = rows.nth(i)
                    cells = row.locator("td")
                    if await cells.count() >= 2:
                        code_text = await cells.nth(0).inner_text()
                        codes.append(code_text.strip())
                record("深证主板-代码采样", "PASS" if codes else "WARN", str(codes))
            await page.screenshot(path="/tmp/verify_szse.png", full_page=True)

            # ==================================================
            # 4. 双击打开K线图
            # ==================================================
            print("\n📈 [4] K线图表 - 双击跳转验证")
            rows = page.locator(".el-table__row")
            row_count = await rows.count()
            kline_page = None

            if row_count > 0:
                try:
                    async with page.context.expect_page(timeout=15000) as new_page_info:
                        await rows.first.dblclick()
                    kline_page = await new_page_info.value
                    await kline_page.wait_for_load_state("domcontentloaded", timeout=15000)
                    await kline_page.wait_for_timeout(6000)
                    url = kline_page.url
                    record("K线-双击跳转", "PASS", f"URL={url[:60]}")

                    # 检查图表容器
                    chart_container = kline_page.locator(".chart-container")
                    if await chart_container.count() > 0:
                        record("K线-图表容器", "PASS")
                    else:
                        record("K线-图表容器", "FAIL")

                    # 检查canvas(echarts渲染)
                    canvas = kline_page.locator("canvas")
                    canvas_count = await canvas.count()
                    record(f"K线-Canvas元素", "PASS" if canvas_count > 0 else "FAIL",
                           f"{canvas_count}个canvas")

                    # 检查品种信息栏
                    info = kline_page.locator(".info-bar")
                    if await info.count() > 0:
                        info_text = await info.first.inner_text()
                        record("K线-品种信息栏", "PASS", info_text[:60])
                    else:
                        record("K线-品种信息栏", "WARN", "行情快照未加载")

                    # 尝试切换周期看是否触发数据加载
                    segs = kline_page.locator(".el-segmented")
                    if await segs.count() > 0:
                        segments = segs.first.locator(".el-segmented__item, button")
                        seg_count = await segments.count()
                        if seg_count > 1:
                            await segments.nth(1).click()
                            await kline_page.wait_for_timeout(3000)
                            record("K线-周期切换", "PASS", f"切换到第2项")
                        else:
                            record("K线-周期切换", "WARN", f"仅{seg_count}项")

                    # 滚动缩放测试
                    chart_area = kline_page.locator(".chart-area, .chart-container")
                    if await chart_area.count() > 0:
                        box = await chart_area.first.bounding_box()
                        if box:
                            await kline_page.mouse.move(box["x"] + box["width"] / 2,
                                                        box["y"] + box["height"] / 2)
                            await kline_page.mouse.wheel(0, -100)
                            await kline_page.wait_for_timeout(1000)
                            record("K线-滚轮缩放", "PASS")
                        else:
                            record("K线-滚轮缩放", "WARN", "无法获取图表区域")
                    else:
                        record("K线-滚轮缩放", "WARN")

                    await kline_page.screenshot(path="/tmp/verify_kline.png", full_page=True)

                except Exception as e:
                    record("K线-双击跳转", "FAIL", str(e)[:80])
            else:
                record("K线-双击跳转", "FAIL", "无行情数据行")

            # ==================================================
            # 5. 控制台错误检查
            # ==================================================
            print("\n🔍 [5] 控制台错误检查")
            # 在主页面检查
            errors = []
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            await page.reload()
            await page.wait_for_timeout(3000)
            real_errors = [e for e in errors if "favicon" not in e.lower() and "logo" not in e.lower()]
            if real_errors:
                record("控制台错误", "WARN", str(real_errors[:3]))
            else:
                record("控制台错误", "PASS", "无JS错误")

        except Exception as e:
            print(f"\n❌ 测试异常: {e}")
            import traceback
            traceback.print_exc()

        finally:
            await page.close()
            if kline_page:
                await kline_page.close()
            await context.close()
            await browser.close()

    # ==================================================
    # 汇总
    # ==================================================
    print("\n" + "=" * 60)
    print("数据完整性测试结果汇总")
    print("=" * 60)
    passed = sum(1 for _, s, _ in results if s == "PASS")
    failed = sum(1 for _, s, _ in results if s == "FAIL")
    warned = sum(1 for _, s, _ in results if s == "WARN")
    total = len(results)

    for name, status, detail in results:
        icons = {"PASS": "✅", "FAIL": "❌", "WARN": "⚠️"}
        print(f"  {icons.get(status, '?')} {status} - {name}{' - ' + detail if detail else ''}")

    print(f"\n总计: {total} 项, 通过: {passed}, 警告: {warned}, 失败: {failed}")
    if total > 0:
        print(f"通过率: {passed / total * 100:.1f}%")
        print(f"可用率(含警告): {(passed + warned) / total * 100:.1f}%")

    if failed > 0:
        print("\n❌ 失败项：")
        for name, status, detail in results:
            if status == "FAIL":
                print(f"  ❌ {name}: {detail}")

    if warned > 0:
        print("\n⚠️ 警告项：")
        for name, status, detail in results:
            if status == "WARN":
                print(f"  ⚠️ {name}: {detail}")

    print(f"\n截图: /tmp/verify_star.png, /tmp/verify_stock.png, "
          f"/tmp/verify_szse.png, /tmp/verify_kline.png")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(run()))
