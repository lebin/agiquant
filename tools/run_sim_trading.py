#!/usr/bin/env python3
"""
AgiQuant 仿真交易综合管理脚本
- 加载活跃主力合约
- 取消旧 pending 订单
- 创建仿真交易订单（内置仿真立即成交）
- 持续监控持仓和资金变化

用法: python3 tools/run_sim_trading.py [--monitor] [--max N]
"""
import os, sys, time, json, argparse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
from datetime import datetime
from src.auth.service import auth_service
from src.api.auth_api import create_jwt_token

BASE = 'http://localhost:8000/api/v1'

def get_token(username='trader', password='trader123'):
    """通过 auth_service 获取 JWT token"""
    user = auth_service.authenticate(username, password)
    if not user:
        raise RuntimeError(f"认证失败: {username}")
    token = create_jwt_token(user.id, user.username, user.role, user.is_staff, user.is_superuser)
    return token, user.id

def load_main_future_contracts():
    """从 data/main/ 加载所有活跃主力合约，返回 symbol 列表"""
    symbols = []
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    main_dir = os.path.join(project_root, 'data', 'main')
    
    if not os.path.isdir(main_dir):
        print("  data/main/ 目录不存在")
        return symbols
    
    for fname in sorted(os.listdir(main_dir)):
        if not fname.startswith('main_future_') or not fname.endswith('.json'):
            continue
        exchange = fname.replace('main_future_', '').replace('.json', '').upper()
        with open(os.path.join(main_dir, fname)) as f:
            data = json.load(f)
        
        # 取最新一条记录（按key排序取最后一个，或用 _last key）
        if not data:
            continue
        keys = sorted(data.keys())
        latest_key = keys[-1]
        latest = data[latest_key]
        
        if isinstance(latest, dict):
            for variant_code, contract_code in latest.items():
                if contract_code:
                    symbol = f"{contract_code}.{exchange}"
                    symbols.append(symbol)
    
    return symbols

def cancel_pending_orders(headers):
    """逐一取消 pending 状态订单"""
    # 先获取所有订单，筛选 pending 的
    resp = requests.get(f'{BASE}/orders?page_size=100', headers=headers)
    if not resp.ok:
        print(f"获取订单列表失败: {resp.status_code}")
        return 0
    
    items = resp.json().get('items', [])
    pending = [item for item in items if item.get('status') == 'pending']
    
    if not pending:
        print("  没有 pending 订单")
        return 0
    
    print(f"  找到 {len(pending)} 个 pending 订单")
    cancelled = 0
    for item in pending:
        resp = requests.post(f"{BASE}/orders/{item['id']}/cancel", headers=headers)
        if resp.ok:
            cancelled += 1
            if cancelled <= 5 or cancelled % 20 == 0:
                print(f"  撤销: {item['order_id']} {item['symbol']}")
        else:
            print(f"  撤销失败: {item['order_id']} {item['symbol']} - {resp.status_code}")
        time.sleep(0.02)
    return cancelled

def create_and_check_orders(headers, account_id, symbols):
    """创建订单并检查成交状态"""
    results = {'filled': 0, 'pending': 0, 'failed': 0}
    for i, sym in enumerate(symbols):
        side = 'buy' if i % 2 == 0 else 'sell'
        try:
            resp = requests.post(f'{BASE}/orders', headers=headers, json={
                'account_id': account_id,
                'symbol': sym,
                'side': side,
                'type': 'market',
                'quantity': 1.0,
                'price': 100.0
            })
            if resp.ok:
                data = resp.json()
                time.sleep(0.05)
                # 检查成交状态
                check_resp = requests.get(f"{BASE}/orders/{data['id']}", headers=headers)
                if check_resp.ok:
                    status = check_resp.json().get('status', '?')
                    if status == 'filled':
                        results['filled'] += 1
                        if results['filled'] <= 10 or results['filled'] % 10 == 0:
                            print(f"  ✓ filled: {data['order_id']} {sym} {side}")
                    else:
                        results['pending'] += 1
                        print(f"  ⚠ {status}: {data['order_id']} {sym} {side}")
            else:
                results['failed'] += 1
                if results['failed'] <= 5:
                    print(f"  ✗ 失败: {sym} {side} - {resp.status_code} {resp.text[:60]}")
        except Exception as e:
            results['failed'] += 1
            print(f"  ✗ 异常: {sym} - {e}")
        time.sleep(0.03)
    return results

def show_status(headers, account_id):
    """显示账户、持仓、订单状态"""
    resp = requests.get(f'{BASE}/accounts/{account_id}', headers=headers)
    if not resp.ok:
        print(f"获取账户失败: {resp.status_code}")
        return
    a = resp.json()
    
    margin = a.get('margin_used') or 0
    print(f"\n{'='*60}")
    print(f"账户: {a['name']}")
    print(f"余额: {a['balance']:,.2f}  可用: {a['available']:,.2f}  保证金: {margin:,.2f}")
    print(f"{'='*60}")
    
    # 持仓统计
    resp = requests.get(f'{BASE}/positions', headers=headers)
    if resp.ok:
        data = resp.json()
        items = data.get('items', data) if isinstance(data, dict) else data
        if isinstance(items, list) and items:
            pos_count = len([p for p in items if p.get('qty', 0) != 0])
            print(f"持仓品种: {pos_count}")
        else:
            print("持仓: 无")
    
    # 订单统计
    resp = requests.get(f'{BASE}/orders?page_size=100', headers=headers)
    if resp.ok:
        items = resp.json().get('items', [])
        filled = sum(1 for i in items if i.get('status') == 'filled')
        pending = sum(1 for i in items if i.get('status') == 'pending')
        cancelled = sum(1 for i in items if i.get('status') == 'cancelled')
        print(f"订单: 总计{len(items)} | filled={filled} | pending={pending} | cancelled={cancelled}")
    
    # 交易记录
    try:
        from src.core.storage.database import db_manager
        from sqlalchemy import text
        trade_count = db_manager.fetch_one(text("SELECT COUNT(*) as cnt FROM trades"))
        print(f"交易记录: {trade_count['cnt'] if trade_count else 0} 条")
    except Exception:
        pass

def monitor_loop(headers, account_id, interval=5):
    """持续监控"""
    print(f"\n{'='*60}")
    print("持续监控中 (Ctrl+C 停止)")
    print(f"{'='*60}")
    
    prev_balance = None
    round_num = 0
    try:
        while True:
            round_num += 1
            now = datetime.now().strftime('%H:%M:%S')
            
            resp = requests.get(f'{BASE}/accounts/{account_id}', headers=headers)
            if resp.ok:
                a = resp.json()
                balance = a['balance']
                available = a['available']
                margin = a.get('margin_used') or 0
                
                delta = ''
                if prev_balance is not None:
                    d = balance - prev_balance
                    delta = f" (Δ {d:+.2f})"
                print(f"[{now}] #{round_num} 余额: {balance:,.2f}{delta}  可用: {available:,.2f}  保证金: {margin:,.2f}")
                prev_balance = balance
            
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\n监控已停止")

def main():
    parser = argparse.ArgumentParser(description='AgiQuant 仿真交易管理')
    parser.add_argument('--monitor', action='store_true', help='持续监控模式')
    parser.add_argument('--max', type=int, default=0, help='最大交易品种数 (0=全部)')
    args = parser.parse_args()
    
    print("AgiQuant 仿真交易管理")
    print("=" * 60)
    
    # 1. 认证
    token, user_id = get_token()
    headers = {'Authorization': f'Bearer {token}'}
    print(f"认证成功, user_id={user_id}")
    
    # 2. 获取或创建账户
    resp = requests.get(f'{BASE}/accounts/', headers=headers)
    if not resp.ok:
        print(f"获取账户失败: {resp.status_code}")
        return 1
    
    accounts = resp.json()
    sim_accounts = [a for a in accounts if a.get('account_mode') == 'builtin_sim']
    
    if not sim_accounts:
        print("创建内置仿真账户...")
        resp = requests.post(f'{BASE}/accounts/', headers=headers, json={
            'name': '日内高频仿真账户',
            'account_type': 'futures',
            'account_mode': 'builtin_sim',
            'broker': 'AgiQuant',
            'initial_capital': 5000000.0
        })
        if resp.ok:
            account_id = resp.json()['id']
            print(f"账户创建成功: {account_id}")
        else:
            print(f"创建账户失败: {resp.text}")
            return 1
    else:
        account_id = sim_accounts[0]['id']
        print(f"使用账户: {account_id} ({sim_accounts[0]['name']})")
    
    # 3. 加载活跃合约
    print("\n加载活跃主力合约...")
    symbols = load_main_future_contracts()
    if symbols:
        print(f"  已加载 {len(symbols)} 个活跃合约")
    else:
        print("  无数据，使用测试合约")
        symbols = ['rb2610.SHFE', 'ag2612.SHFE', 'cu2608.SHFE', 'au2608.SHFE']
    
    # 过滤数量
    if args.max > 0:
        symbols = symbols[:args.max]
        print(f"  限制为前 {args.max} 个")
    
    if not symbols:
        print("无可用合约")
        return 1
    
    if args.monitor:
        monitor_loop(headers, account_id)
        return 0
    
    # 4. 取消旧订单
    print("\n取消旧 pending 订单...")
    cancelled = cancel_pending_orders(headers)
    print(f"  已取消 {cancelled} 个")
    
    # 5. 创建新订单
    print(f"\n创建新订单 ({len(symbols)} 个合约)...")
    results = create_and_check_orders(headers, account_id, symbols)
    print(f"\n结果: filled={results['filled']} pending={results['pending']} failed={results['failed']}")
    
    # 6. 显示状态
    show_status(headers, account_id)
    
    # 7. 检查是否有未成交的
    if results['pending'] > 0:
        print(f"\n⚠ 有 {results['pending']} 个订单未成交，请检查")
    
    print(f"\n使用 --monitor 启动持续监控，使用 --max N 限制品种数量")

if __name__ == '__main__':
    main()
