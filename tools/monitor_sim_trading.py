#!/usr/bin/env python3
"""
仿真交易实时监控脚本
持续监控: 账户余额、持仓、订单、盈亏
"""
import sys, os, json, time, requests
from datetime import datetime
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['AITRADING_MASTER_KEY'] = 'Zlb!!2026@0610+'
os.environ['JWT_SECRET'] = 'agiquant-jwt-secret-2026'
os.environ['DATABASE_URL'] = 'sqlite:///data/trading.db'

BASE = 'http://localhost:8000'
INTERVAL = 3  # Poll interval in seconds


def get_token():
    from src.auth.service import auth_service
    from src.api.auth_api import create_jwt_token
    user = auth_service.get_user_by_username('trader')
    return create_jwt_token(user.id, user.username, user.role, user.is_staff, user.is_superuser)


def main():
    args = sys.argv[1:]
    account_id = args[0] if args else None
    if not account_id:
        # Auto-discover
        resp = requests.get(f'{BASE}/api/v1/accounts/', headers={'Authorization': f'Bearer {get_token()}'})
        data = resp.json()
        items = data if isinstance(data, list) else data.get('items', data.get('data', {}).get('items', []))
        if items:
            account_id = items[0].get('account_id', items[0].get('id', ''))
        if not account_id:
            print("No account found")
            return

    TOKEN = get_token()
    HEADERS = {'Authorization': f'Bearer {TOKEN}'}

    print("=" * 70)
    print(f"  AgiQuant 仿真交易监控")
    print(f"  账户: {account_id}")
    print(f"  刷新间隔: {INTERVAL}s | Ctrl+C 停止")
    print("=" * 70)

    prev_balance = None
    prev_positions = {}
    rounds = 0

    while True:
        try:
            rounds += 1
            
            # Refresh token every 5 rounds
            if rounds % 5 == 0:
                TOKEN = get_token()
                HEADERS = {'Authorization': f'Bearer {TOKEN}'}

            now = datetime.now().strftime("%H:%M:%S")
            lines = [f"\n━━━ [{now}] 第 {rounds} 轮 ━━━"]

            # 1. Account info
            resp = requests.get(f'{BASE}/api/v1/accounts/{account_id}', headers=HEADERS)
            if resp.status_code == 200:
                acct = resp.json()
                balance = acct.get('balance', acct.get('available', 0))
                initial = acct.get('initial_capital', 0)
                equity = acct.get('equity', acct.get('balance', 0))
                pnl = equity - initial if initial else 0
                pnl_pct = (pnl / initial * 100) if initial else 0

                lines.append(f"  资金: {balance:,.0f} | 净值: {equity:,.0f} | 盈亏: {pnl:+,.0f} ({pnl_pct:+.2f}%)")

                if prev_balance is not None:
                    change = balance - prev_balance
                    if abs(change) > 0.01:
                        lines.append(f"    变动: {change:+,.0f}")

                prev_balance = balance
            else:
                lines.append(f"  资金: API错误 ({resp.status_code})")
                time.sleep(INTERVAL)
                continue

            # 2. Positions
            resp = requests.get(f'{BASE}/api/v1/positions', params={'account_id': account_id}, headers=HEADERS)
            positions = []
            if resp.status_code == 200:
                data = resp.json()
                positions = data if isinstance(data, list) else data.get('items', data.get('data', {}).get('items', []))

            pos_count = len(positions) if positions else 0
            lines.append(f"  持仓: {pos_count} 个")

            # Track position changes
            current_positions = {}
            for p in (positions or []):
                symbol = p.get('symbol', '?')
                qty = p.get('qty', p.get('quantity', 0))
                avg = p.get('avg_price', p.get('entry_price', 0))
                current = p.get('current_price', p.get('last_price', avg))
                pnl_pos = (current - avg) * qty if avg and current else 0
                side = "多" if float(qty) > 0 else "空" if float(qty) < 0 else "平"
                current_positions[symbol] = {
                    'qty': qty, 'avg': avg, 'current': current, 'pnl': pnl_pos, 'side': side
                }

            # Show positions sorted by PnL
            if current_positions:
                by_pnl = sorted(current_positions.items(), key=lambda x: x[1]['pnl'], reverse=True)
                show_n = min(10, len(by_pnl))
                lines.append(f"  Top {show_n} 持仓 (按盈亏):")
                for sym, info in by_pnl[:show_n]:
                    lines.append(f"    {sym:<18s} {info['side']} {info['qty']:>6.0f}手  "
                               f"均价{info['avg']:>8.2f}  现价{info['current']:>8.2f}  "
                               f"盈亏{info['pnl']:>+10.0f}")

                if len(by_pnl) > show_n:
                    lines.append(f"    ... 还有 {len(by_pnl)-show_n} 个持仓")

            # Detect new/closed positions
            old_symbols = set(prev_positions.keys())
            new_symbols = set(current_positions.keys())
            opened = new_symbols - old_symbols
            closed = old_symbols - new_symbols
            if opened and prev_positions:
                lines.append(f"  新开仓: {', '.join(sorted(opened)[:8])}")
            if closed and prev_positions:
                lines.append(f"  已平仓: {', '.join(sorted(closed)[:8])}")

            prev_positions = current_positions

            # 3. Orders (recent)
            resp = requests.get(f'{BASE}/api/v1/orders', params={'account_id': account_id, 'limit': 5}, headers=HEADERS)
            recent_orders = []
            if resp.status_code == 200:
                data = resp.json()
                recent_orders = data if isinstance(data, list) else data.get('items', data.get('data', {}).get('items', []))

            if recent_orders:
                filled = [o for o in recent_orders if o.get('status', '') in ('FILLED', 'filled', '成交')][:5]
                pending = [o for o in recent_orders if o.get('status') not in ('FILLED', 'filled', '成交', 'CANCELLED', 'REJECTED')]
                if filled:
                    lines.append(f"  最近成交: {len(filled)} 笔")
                    for o in filled[:3]:
                        lines.append(f"    {o.get('symbol','?'):<15s} {o.get('side','?'):<5s} "
                                   f"{o.get('quantity',0)}手 @{o.get('price',0)}  [{o.get('status','')}]")
                if pending:
                    lines.append(f"  待成交: {len(pending)} 笔")

            # 4. Strategy instance status
            resp = requests.get(f'{BASE}/api/v1/strategy/instances', headers=HEADERS)
            if resp.status_code == 200:
                data = resp.json()
                instances = data if isinstance(data, list) else data.get('items', data.get('data', {}).get('items', []))
                active = [i for i in instances if i.get('status') == 'active']
                lines.append(f"  策略实例: {len(instances)} 个 ({len(active)} 活跃)")

            # Print all lines
            for line in lines:
                print(line)

            time.sleep(INTERVAL)

        except KeyboardInterrupt:
            print(f"\n{'='*70}")
            print("监控已停止")
            break
        except Exception as e:
            print(f"\n  ⚠ 错误: {e}")
            time.sleep(INTERVAL)


if __name__ == '__main__':
    main()
