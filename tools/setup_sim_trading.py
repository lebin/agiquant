#!/usr/bin/env python3
"""
一键设置内置仿真交易环境 v3
修正: 合约格式(symbol.EXCHANGE)、JWT密钥、策略部署
"""
import sys, os, json, time, requests
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['AITRADING_MASTER_KEY'] = 'Zlb!!2026@0610+'
os.environ['JWT_SECRET'] = 'agiquant-jwt-secret-2026'
os.environ['DATABASE_URL'] = 'sqlite:///data/trading.db'

BASE = 'http://localhost:8000'

# ============ Step 0: Auth ============
print("=" * 60)
print("Step 0: 认证")
from src.auth.service import auth_service
from src.api.auth_api import create_jwt_token

user = auth_service.get_user_by_username('trader')
if not user:
    user = auth_service.create_user('trader', 'trader123', 'trader@test.com',
                                     role='admin', is_staff=True, is_superuser=True)
token = create_jwt_token(user.id, user.username, user.role, user.is_staff, user.is_superuser)
HEADERS = {'Authorization': f'Bearer {token}'}
print(f"  Token: {token[:30]}...")

# Verify token against server
resp = requests.get(f'{BASE}/api/v1/accounts/', headers=HEADERS)
print(f"  验证: {resp.status_code}")
if resp.status_code != 200:
    print(f"  认证失败: {resp.text[:200]}")
    sys.exit(1)

# ============ Step 1: Account ============
print("\n" + "=" * 60)
print("Step 1: 仿真账户")
account_id = None
resp = requests.get(f'{BASE}/api/v1/accounts/', headers=HEADERS)
data = resp.json()
items = data if isinstance(data, list) else data.get('items', data.get('data', {}).get('items', []))
for item in items:
    aid = item.get('account_id', item.get('id', ''))
    if aid:
        account_id = aid
        print(f"  已有账户: {account_id}")
        break

if not account_id:
    resp = requests.post(f'{BASE}/api/v1/accounts/', json={
        'name': '日内高频仿真账户',
        'account_type': 'futures',
        'account_mode': 'builtin_sim',
        'broker': 'AgiQuant内置仿真',
        'initial_capital': 5000000.0,
    }, headers=HEADERS)
    if resp.status_code in (200, 201):
        account_id = resp.json().get('account_id', resp.json().get('id', ''))
        print(f"  创建成功: {account_id}")
    else:
        print(f"  Error: {resp.status_code} {resp.text[:200]}")
        sys.exit(1)

# ============ Step 2: Get Contracts ============
print("\n" + "=" * 60)
print("Step 2: 主力合约")

from src.core.data.local_data.main_future import \
    _load_main_future_json, ACTIVE_EXCHANGES, FORBIDDEN_CODES
import glob as _glob

# Build exchange-aware contract list: {product_code: (contract_code, exchange)}
exchange_contracts = {}
for ex in ACTIVE_EXCHANGES:
    main_json = _load_main_future_json(ex)
    last_key = f'{ex}_last'
    sub_map = main_json.get(last_key, {})
    for product, contract in sub_map.items():
        exchange_contracts[product] = (contract, ex.upper())

# Check for local K-line data
available = []
for product, (contract, exchange) in exchange_contracts.items():
    # Skip forbidden
    if product.upper() in FORBIDDEN_CODES:
        continue
    # Check K-line files: data/code/d/{exchange_lower}/{product_lower}/
    csv_dir = f'data/code/d/{exchange.lower()}/{product.lower()}'
    csv_files = _glob.glob(f'{csv_dir}/*_d.csv')
    if csv_files:
        latest_file = sorted(csv_files)[-1]
        contract_code = os.path.basename(latest_file).replace('_d.csv', '')
        symbol = f"{contract_code}.{exchange}"
    else:
        symbol = f"{contract}.{exchange}"
    available.append(symbol)

# Also try data/code/d/{exchange}/{contract_code}_d.csv more directly
if len(available) < 50:
    for product, (contract, exchange) in exchange_contracts.items():
        if product.upper() in FORBIDDEN_CODES:
            continue
        direct_glob = _glob.glob(f'data/code/d/{exchange.lower()}/{product.lower()}*.csv')
        csv_glob2 = _glob.glob(f'data/code/d/{exchange.lower()}/**/*_{contract.lower()}_d.csv', recursive=True)
        if (direct_glob or csv_glob2) and f"{contract}.{exchange}" not in available:
            available.append(f"{contract}.{exchange}")

print(f"  主力合约: {len(exchange_contracts)} 个")
print(f"  有K线数据: {len(available)} 个")
selected = available[:55]
print(f"  选中: {len(selected)} 个")
for s in selected[:10]:
    print(f"    {s}")
if len(selected) > 10:
    print(f"    ... +{len(selected)-10} 个")

if len(selected) == 0:
    print("  无可用合约，使用默认列表")
    selected = [
        "rb2610.SHFE", "hc2610.SHFE", "ru2609.SHFE", "fu2609.SHFE", "au2608.SHFE",
        "ag2608.SHFE", "cu2608.SHFE", "al2608.SHFE", "zn2608.SHFE", "ni2609.SHFE",
        "m2609.DCE", "y2609.DCE", "p2609.DCE", "a2609.DCE", "c2609.DCE",
        "i2609.DCE", "j2609.DCE", "jm2609.DCE", "l2609.DCE", "v2609.DCE",
        "TA2609.CZCE", "MA2609.CZCE", "FG2609.CZCE", "SA2609.CZCE", "CF2609.CZCE",
        "SR2609.CZCE", "OI2609.CZCE", "RM2609.CZCE", "UR2609.CZCE", "PF2608.CZCE",
        "sc2608.INE", "lu2608.INE", "nr2608.INE", "ec2608.INE",
        "IF2609.CFFEX", "IC2609.CFFEX", "IH2609.CFFEX", "IM2609.CFFEX",
        "T2609.CFFEX", "TF2609.CFFEX", "TS2609.CFFEX", "TL2609.CFFEX",
        "lc2609.GFEX", "si2609.GFEX", "ps2609.GFEX", "pd2608.GFEX", "pt2608.GFEX",
        "pp2609.DCE", "eg2609.DCE", "eb2608.DCE", "pg2608.DCE", "cs2609.DCE",
        "SM2609.CZCE", "SF2609.CZCE", "AP2610.CZCE", "CJ2609.CZCE",
    ][:55]

# ============ Step 3: Deploy Strategy ============
print("\n" + "=" * 60)
print("Step 3: 部署策略")

strategy_code = '''"""
日内高频突破策略 - 开盘区间突破 + ATR过滤
"""
from typing import Dict, List, Optional
import math


class IntradayBreakout:
    """日内区间突破策略"""

    def __init__(self):
        self.name = "IntradayBreakout"
        self.description = "开盘区间突破+波动率过滤"
        self.params = {
            "lookback_minutes": 30,
            "breakout_ratio": 1.5,
            "stop_loss_pct": 0.008,
            "take_profit_pct": 0.025,
            "max_positions": 8,
            "volume_ratio": 1.2,
        }
        self._high = {}
        self._low = {}
        self._tr_sum = {}
        self._tr_count = {}
        self._vol_sum = {}
        self._vol_count = {}

    def on_bar(self, bar, positions, account) -> List[Dict]:
        signals = []
        symbol = bar['symbol']
        price = bar['close']
        volume = bar.get('volume', 0)
        high = bar.get('high', price)
        low = bar.get('low', price)

        prev_close = self._low.get(symbol + '_prev', price)
        tr = max(high - low, abs(high - prev_close), abs(low - prev_close))
        self._tr_sum[symbol] = self._tr_sum.get(symbol, 0) + tr
        self._tr_count[symbol] = self._tr_count.get(symbol, 0) + 1
        atr = self._tr_sum[symbol] / max(self._tr_count[symbol], 1)
        self._low[symbol + '_prev'] = price

        self._vol_sum[symbol] = self._vol_sum.get(symbol, 0) + volume
        self._vol_count[symbol] = self._vol_count.get(symbol, 0) + 1
        avg_vol = self._vol_sum[symbol] / max(self._vol_count[symbol], 1)

        ts = bar.get('timestamp', '')
        hour = int(ts[11:13]) if len(ts) > 13 else 0
        minute = int(ts[14:16]) if len(ts) > 16 else 0

        if symbol not in self._high or (hour == 9 and minute <= 30):
            self._high[symbol] = high
            self._low[symbol] = low
        elif hour == 13 and minute <= 35:
            self._high[symbol] = high
            self._low[symbol] = low
        else:
            total_min = hour * 60 + minute
            open_start = 9 * 60 + 30
            if total_min <= open_start + self.params['lookback_minutes']:
                self._high[symbol] = max(self._high.get(symbol, 0), high)
                self._low[symbol] = min(self._low.get(symbol, float('inf')), low)

        total_min = hour * 60 + minute
        if total_min <= 9 * 60 + 30 + self.params['lookback_minutes']:
            return signals

        cur_pos = positions.get(symbol, {}) if positions else {}
        cur_qty = cur_pos.get('qty', 0) if cur_pos else 0
        cur_avg = cur_pos.get('avg_price', 0) if cur_pos else 0
        n_pos = sum(1 for p in (positions or {}).values() if p and p.get('qty', 0) != 0) if positions else 0

        vol_spike = volume > avg_vol * self.params['volume_ratio'] if avg_vol > 0 else False
        range_high = self._high.get(symbol, 0)
        range_low = self._low.get(symbol, float('inf'))

        if price > range_high and atr > 0 and vol_spike and cur_qty <= 0 and n_pos < self.params['max_positions']:
            cap = (account or {}).get('available', 100000) / max(self.params['max_positions'], 1) * 0.25
            qty = max(1, int(cap / max(price * 10, 1)))
            signals.append({'action': 'BUY', 'symbol': symbol, 'price': price, 'volume': qty, 'order_type': 'MARKET', 'reason': '突破高点'})

        if price < range_low and atr > 0 and vol_spike and cur_qty >= 0 and n_pos < self.params['max_positions']:
            cap = (account or {}).get('available', 100000) / max(self.params['max_positions'], 1) * 0.25
            qty = max(1, int(cap / max(price * 10, 1)))
            signals.append({'action': 'SELL', 'symbol': symbol, 'price': price, 'volume': qty, 'order_type': 'MARKET', 'reason': '跌破低点'})

        if cur_qty != 0 and cur_avg > 0:
            pnl = (price - cur_avg) / cur_avg
            if cur_qty < 0:
                pnl = -pnl
            if pnl <= -self.params['stop_loss_pct']:
                signals.append({'action': 'SELL' if cur_qty > 0 else 'BUY', 'symbol': symbol, 'price': price, 'volume': abs(cur_qty), 'order_type': 'MARKET', 'reason': f'止损 {pnl*100:.1f}%'})
            elif pnl >= self.params['take_profit_pct']:
                signals.append({'action': 'SELL' if cur_qty > 0 else 'BUY', 'symbol': symbol, 'price': price, 'volume': abs(cur_qty), 'order_type': 'MARKET', 'reason': f'止盈 {pnl*100:.1f}%'})

        if hour == 14 and minute >= 50 and cur_qty != 0:
            signals.append({'action': 'SELL' if cur_qty > 0 else 'BUY', 'symbol': symbol, 'price': price, 'volume': abs(cur_qty), 'order_type': 'MARKET', 'reason': '收盘平仓'})

        return signals

    def on_tick(self, tick, positions, account) -> List[Dict]:
        return []

    def reset(self):
        self._high = {}
        self._low = {}
        self._tr_sum = {}
        self._tr_count = {}
        self._vol_sum = {}
        self._vol_count = {}
'''

# Save/deploy custom strategy
resp = requests.post(f'{BASE}/api/v1/custom_strategy/save', json={
    'name': 'IntradayBreakout', 'description': '日内区间突破-50品种', 'code': strategy_code
}, headers=HEADERS)
print(f"  保存策略: {resp.status_code}")

strategy_id = None
if resp.status_code in (200, 201):
    strategy_id = resp.json().get('id', resp.json().get('strategy_id', ''))
    print(f"  策略ID: {strategy_id}")

if strategy_id:
    resp = requests.post(f'{BASE}/api/v1/custom_strategy/{strategy_id}/verify', headers=HEADERS)
    print(f"  验证: {resp.status_code}")
    
    resp = requests.post(f'{BASE}/api/v1/custom_strategy/{strategy_id}/deploy', headers=HEADERS)
    print(f"  部署: {resp.status_code}")
    if resp.status_code not in (200, 201):
        print(f"    错误: {resp.text[:300]}")

# ============ Step 4: Create Instance ============
print("\n" + "=" * 60)
print("Step 4: 创建策略实例")

resp = requests.get(f'{BASE}/api/v1/strategy/list', headers=HEADERS)
strategies = resp.json().get('items', resp.json().get('data', {}).get('items', []))
strategy_code_ref = 'IntradayBreakout'
for s in strategies:
    if 'Breakout' in s.get('name', s.get('strategy_name', '')):
        sc = s.get('strategy_code', s.get('code', s.get('id', '')))
        if sc:
            strategy_code_ref = sc

print(f"  策略引用: {strategy_code_ref}")

# Delete old instances
resp = requests.get(f'{BASE}/api/v1/strategy/instances', headers=HEADERS)
old_instances = resp.json().get('items', resp.json().get('data', {}).get('items', []))
for inst in old_instances:
    inst_id = inst.get('id', inst.get('instance_id', ''))
    if inst_id:
        requests.delete(f'{BASE}/api/v1/strategy/instances/{inst_id}', headers=HEADERS)
        print(f"  删除旧实例: {inst_id}")

# Create new instance
resp = requests.post(f'{BASE}/api/v1/strategy/instances', json={
    'name': f'高频突破-{len(selected)}品种',
    'strategy_code': strategy_code_ref,
    'symbols': selected,
    'parameters': {"lookback_minutes": 30, "breakout_ratio": 1.5, "stop_loss_pct": 0.008, "take_profit_pct": 0.025, "max_positions": 8, "volume_ratio": 1.2},
    'initial_capital': 5000000.0,
}, headers=HEADERS)
print(f"  创建实例: {resp.status_code}")

instance_id = None
if resp.status_code in (200, 201):
    instance_id = resp.json().get('id', resp.json().get('instance_id', ''))
    print(f"  实例ID: {instance_id}")
    print(f"  品种数: {len(selected)}")
else:
    print(f"  Error: {resp.text[:500]}")

if instance_id:
    resp = requests.post(f'{BASE}/api/v1/strategy/instances/{instance_id}/activate', headers=HEADERS)
    print(f"  激活: {resp.status_code}")
    if resp.status_code not in (200, 201):
        print(f"    {resp.text[:200]}")

# ============ Step 5: Place Orders ============
print("\n" + "=" * 60)
print("Step 5: 发送仿真交易订单")

success = 0
fail = 0
for i, contract in enumerate(selected):
    od = {
        'account_id': account_id,
        'symbol': contract,
        'side': 'buy' if i % 2 == 0 else 'sell',
        'type': 'market',
        'quantity': 1,
        'price': 0,
        'idempotent_key': f'sim_{int(time.time())}_{i:03d}',
    }
    resp = requests.post(f'{BASE}/api/v1/orders', json=od, headers=HEADERS)
    if resp.status_code in (200, 201):
        success += 1
    else:
        fail += 1
        if fail <= 3:
            print(f"  ✗ {contract}: {resp.status_code} - {resp.text[:100]}")

print(f"  成功: {success}, 失败: {fail}")

# ============ Summary ============
print(f"\n{'='*60}")
print("设置完成")
print(f"  账户: {account_id}")
print(f"  合约: {len(selected)} 个 {success} 已下单")
print(f"  策略: IntradayBreakout (日内突破)")
print(f"  资金: 5,000,000 元")
print(f"  监控: python3 tools/monitor_sim_trading.py {account_id}")
print(f"{'='*60}")
