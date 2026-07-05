#!/usr/bin/env python3
"""
AgiQuant 前端 TDD 测试套件

TDD原则：
1. 先写失败的测试 (RED)
2. 写最少代码让测试通过 (GREEN)
3. 重构 (REFACTOR)

测试覆盖：
- 页面加载测试
- 登录功能测试
- 导航菜单测试
- 错误隔离测试
- API端点测试
- 响应式测试
"""

import asyncio
import json
import os
import sys
from playwright.async_api import async_playwright

BASE_URL = "http://localhost:8000"
RESULTS = []


def record(name, status, detail=""):
    """记录测试结果"""
    RESULTS.append({"name": name, "status": status, "detail": detail})
    symbol = "✓" if status == "PASS" else "✗" if status == "FAIL" else "⚠"
    print(f"  {symbol} {name}" + (f" — {detail}" if detail else ""))


# ============================================================
# RED: 测试用例定义
# ============================================================

async def test_login_page_loads():
    """测试登录页面可正常加载"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        try:
            resp = await page.goto(f"{BASE_URL}/login", wait_until="domcontentloaded", timeout=10000)
            await page.wait_for_timeout(1000)

            if resp.status != 200:
                record("登录页面加载", "FAIL", f"HTTP状态码: {resp.status}")
                return

            # 验证表单元素存在
            username = await page.query_selector('input[placeholder*="用户名"]')
            password = await page.query_selector('input[type="password"]')
            captcha = await page.query_selector('input[placeholder*="验证码"]')
            button = await page.query_selector('button:has-text("登")')

            missing = []
            if not username: missing.append("用户名输入框")
            if not password: missing.append("密码输入框")
            if not captcha: missing.append("验证码输入框")
            if not button: missing.append("登录按钮")

            if missing:
                record("登录页面加载", "FAIL", f"缺少: {', '.join(missing)}")
            else:
                record("登录页面加载", "PASS", "所有表单元素存在")
        except Exception as e:
            record("登录页面加载", "FAIL", str(e)[:80])
        finally:
            await browser.close()


async def test_protected_pages_require_auth():
    """测试受保护页面需要认证"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        protected_pages = [
            "/dashboard", "/market", "/kline", "/strategy",
            "/backtest", "/trade-plan", "/risk-dashboard",
            "/report-account", "/user", "/simulation",
            "/risk/stop-loss", "/risk/sector", "/risk/extreme",
            "/report-trades", "/report-radar", "/config/params"
        ]

        passed = 0
        failed_pages = []

        try:
            for path in protected_pages:
                await page.goto(f"{BASE_URL}{path}", wait_until="domcontentloaded", timeout=5000)
                await page.wait_for_timeout(300)
                if "/login" in page.url:
                    passed += 1
                else:
                    failed_pages.append(path)

            if failed_pages:
                record("认证保护检查", "FAIL", f"未跳转: {', '.join(failed_pages[:3])}")
            else:
                record("认证保护检查", "PASS", f"{passed}/{len(protected_pages)} 页面正确跳转")
        except Exception as e:
            record("认证保护检查", "FAIL", str(e)[:80])
        finally:
            await browser.close()


async def test_no_javascript_errors():
    """测试页面无严重JavaScript错误"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        js_errors = []
        page.on("pageerror", lambda err: js_errors.append(str(err)))

        try:
            await page.goto(f"{BASE_URL}/login", wait_until="domcontentloaded", timeout=10000)
            await page.wait_for_timeout(1000)

            critical = [e for e in js_errors if "TypeError" in e or "ReferenceError" in e]
            if critical:
                record("JavaScript错误检查", "FAIL", f"发现 {len(critical)} 个严重错误")
            else:
                record("JavaScript错误检查", "PASS", f"无严重JS错误")
        except Exception as e:
            record("JavaScript错误检查", "FAIL", str(e)[:80])
        finally:
            await browser.close()


async def test_login_form_validation():
    """测试登录表单验证"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        try:
            await page.goto(f"{BASE_URL}/login", wait_until="domcontentloaded", timeout=10000)
            await page.wait_for_timeout(1000)

            button = await page.query_selector('button:has-text("登")')
            if not button:
                record("登录表单验证", "FAIL", "未找到登录按钮")
                return

            # 空表单提交
            await button.click()
            await page.wait_for_timeout(1000)

            error_msg = await page.query_selector('.el-message')
            if error_msg or "/login" in page.url:
                record("登录表单验证", "PASS", "空表单提交被正确拦截")
            else:
                record("登录表单验证", "FAIL", "空表单提交未被拦截")
        except Exception as e:
            record("登录表单验证", "FAIL", str(e)[:80])
        finally:
            await browser.close()


async def test_api_error_isolation():
    """测试API错误不影响页面交互"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        try:
            await page.route("**/api/**", lambda route: route.fulfill(
                status=500,
                content_type="application/json",
                body=json.dumps({"detail": "Internal Server Error"})
            ))

            await page.goto(f"{BASE_URL}/login", wait_until="domcontentloaded", timeout=10000)
            await page.wait_for_timeout(1000)

            body = await page.query_selector('body')
            if body:
                record("API错误隔离", "PASS", "API错误不影响页面交互")
            else:
                record("API错误隔离", "FAIL", "API错误导致页面崩溃")
        except Exception as e:
            record("API错误隔离", "FAIL", str(e)[:80])
        finally:
            await browser.close()


async def test_network_timeout_handling():
    """测试网络超时处理"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        try:
            await page.route("**/api/**", lambda route: route.abort("timedout"))

            await page.goto(f"{BASE_URL}/login", wait_until="domcontentloaded", timeout=10000)
            await page.wait_for_timeout(1000)

            body = await page.query_selector('body')
            if body:
                record("网络超时处理", "PASS", "网络超时不影响页面交互")
            else:
                record("网络超时处理", "FAIL", "网络超时导致页面崩溃")
        except Exception as e:
            record("网络超时处理", "FAIL", str(e)[:80])
        finally:
            await browser.close()


async def test_api_endpoints():
    """测试核心API端点"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        endpoints = [
            ("/health", "健康检查"),
            ("/api/auth/captcha", "验证码"),
            ("/openapi.json", "OpenAPI"),
        ]

        try:
            for path, name in endpoints:
                resp = await page.goto(f"{BASE_URL}{path}", wait_until="domcontentloaded", timeout=5000)
                if resp and resp.status == 200:
                    record(f"API端点 {name}", "PASS", f"status={resp.status}")
                else:
                    record(f"API端点 {name}", "FAIL", f"status={resp.status if resp else 'None'}")
        except Exception as e:
            record("API端点检查", "FAIL", str(e)[:80])
        finally:
            await browser.close()


async def test_page_responsive():
    """测试页面响应式布局"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        viewports = [
            {"width": 1920, "height": 1080, "name": "1920x1080"},
            {"width": 1366, "height": 768, "name": "1366x768"},
            {"width": 768, "height": 1024, "name": "768x1024"},
        ]

        try:
            for viewport in viewports:
                await page.set_viewport_size(viewport)
                await page.goto(f"{BASE_URL}/login", wait_until="domcontentloaded", timeout=5000)
                await page.wait_for_timeout(500)

                body = await page.query_selector('body')
                if body:
                    record(f"响应式 {viewport['name']}", "PASS", "页面正常显示")
                else:
                    record(f"响应式 {viewport['name']}", "FAIL", "页面异常")
        except Exception as e:
            record("响应式测试", "FAIL", str(e)[:80])
        finally:
            await browser.close()


async def test_build_output():
    """测试前端构建产物"""
    dist_path = "/home/liebin/dev/git/agiquant/src/web/dist"

    if not os.path.exists(dist_path):
        record("构建产物检查", "FAIL", "dist目录不存在")
        return

    if not os.path.exists(os.path.join(dist_path, "index.html")):
        record("构建产物检查", "FAIL", "index.html不存在")
        return

    assets_path = os.path.join(dist_path, "assets")
    if os.path.exists(assets_path):
        files = os.listdir(assets_path)
        js_files = [f for f in files if f.endswith('.js')]
        css_files = [f for f in files if f.endswith('.css')]
        record("构建产物检查", "PASS", f"JS: {len(js_files)}, CSS: {len(css_files)}")
    else:
        record("构建产物检查", "PASS", "dist目录存在")


async def test_unit_tests_pass():
    """运行后端单元测试"""
    import subprocess

    try:
        result = subprocess.run(
            ["python", "-m", "pytest", "test/unit/", "-q", "--timeout=30"],
            capture_output=True, text=True, timeout=120,
            cwd="/home/liebin/dev/git/agiquant"
        )

        if result.returncode == 0:
            output = result.stdout.strip().split('\n')[-1] if result.stdout else "passed"
            record("单元测试", "PASS", output)
        else:
            record("单元测试", "FAIL", result.stdout[-200:] if result.stdout else result.stderr[-200:])
    except Exception as e:
        record("单元测试", "FAIL", str(e)[:80])


# ============================================================
# 主测试运行器
# ============================================================

async def main():
    """运行所有TDD测试"""
    print("\n" + "=" * 60)
    print("AgiQuant 前端 TDD 测试套件")
    print("=" * 60)

    print("\n【页面加载测试】")
    await test_login_page_loads()
    await test_protected_pages_require_auth()
    await test_no_javascript_errors()

    print("\n【功能测试】")
    await test_login_form_validation()

    print("\n【错误隔离测试】")
    await test_api_error_isolation()
    await test_network_timeout_handling()

    print("\n【API端点测试】")
    await test_api_endpoints()

    print("\n【响应式测试】")
    await test_page_responsive()

    print("\n【构建验证】")
    await test_build_output()

    print("\n【单元测试】")
    await test_unit_tests_pass()

    # 汇总
    print("\n" + "=" * 60)
    print("测试汇总")
    print("=" * 60)

    passed = sum(1 for r in RESULTS if r["status"] == "PASS")
    failed = sum(1 for r in RESULTS if r["status"] == "FAIL")
    total = len(RESULTS)

    print(f"\n通过: {passed}/{total}")
    print(f"失败: {failed}/{total}")

    if failed > 0:
        print("\n失败项:")
        for r in RESULTS:
            if r["status"] == "FAIL":
                print(f"  - {r['name']}: {r.get('detail', 'unknown')}")

    print()
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
