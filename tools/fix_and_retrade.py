#!/usr/bin/env python3
"""Fix incorrect contract symbols and re-send orders with correct ones."""
import sys, os, json, requests, time, glob

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['AITRADING_MASTER_KEY'] = 'Zlb!!2026@0610+'
os.environ['JWT_SECRET'] = 'agiquant-jwt-secret-2026'
os.environ['DATABASE_URL'] = 'sqlite:///data/trading.db'

from src.core.data.local_data.main_future import _load_main_future_json, ACTIVE_EXCHANGES, FORBIDDEN_CODES
from src.auth.service import auth_service
from src.api.auth_api import create_jwt_token

BASE = 'http://localhost:8000'
user = auth_service.get_user_by_username('trader')
token = create_jwt_token(user.id, user.username, user.role, user.is_staff, user.is_superuser)
H = {'Authorization': f'Bearer {token}'}

# ====== Get correct contracts ======
correct = []
for ex in ACTIVE_EXCHANGES:
    main_json = _load_main_future_json(ex)
    sub_map = main_json.get(f'{ex}_last', {})
    for product, contract in sub_map.items():
        if product.upper() in FORBIDDEN_CODES:
            continue
        # Check K-line data
        has_data = bool(glob.glob(f'data/code/d/{ex}/{product.lower()}/**/{contract.lower()}_d.csv', recursive=True))
        has_data = has_data or bool(glob.glob(f'data/code/d/{ex}/{contract.lower()}_d.csv'))
        has_data = has_data or bool(glob.glob(f'data/code/d/{ex}/*/{contract.lower()}_d.csv'))
        if has_data:
            correct.append(f"{contract}.{ex.upper()}")

print(f"Correct contracts: {len(correct)}")
selected = correct[:55]

# Add more from well-known list if needed
backup = [
    "rb2610.SHFE","hc2610.SHFE","ru2609.SHFE","fu2609.SHFE","au2608.SHFE","ag2608.SHFE",
    "cu2608.SHFE","al2608.SHFE","zn2608.SHFE","ni2609.SHFE","sn2608.SHFE","pb2608.SHFE",
    "sp2609.SHFE","br2609.SHFE","ao2609.SHFE","ss2608.SHFE","bu2609.SHFE",
    "m2609.DCE","y2609.DCE","p2609.DCE","a2609.DCE","c2609.DCE","i2609.DCE",
    "j2609.DCE","jm2609.DCE","l2609.DCE","v2609.DCE","pp2609.DCE","eg2609.DCE",
    "eb2608.DCE","pg2608.DCE","cs2609.DCE","lh2609.DCE","jd2608.DCE","b2609.DCE",
    "TA2609.CZCE","MA2609.CZCE","FG2609.CZCE","SA2609.CZCE","CF2609.CZCE",
    "SR2609.CZCE","OI2609.CZCE","RM2609.CZCE","UR2609.CZCE","PF2608.CZCE",
    "SM2609.CZCE","SF2609.CZCE","CJ2609.CZCE","AP2610.CZCE","SH2609.CZCE",
    "PX2609.CZCE","CY2609.CZCE",
    "sc2608.INE","lu2608.INE","nr2608.INE","ec2608.INE",
    "IF2609.CFFEX","IC2609.CFFEX","IH2609.CFFEX","IM2609.CFFEX",
    "T2609.CFFEX","TF2609.CFFEX","TS2609.CFFEX","TL2609.CFFEX",
    "lc2609.GFEX","si2609.GFEX","ps2609.GFEX","pd2608.GFEX","pt2608.GFEX",
]
for c in backup:
    if c not in selected and len(selected) < 55:
        selected.append(c)
selected = selected[:55]
print(f"Selected: {len(selected)}")
for s in selected[:5]: print(f"  {s}")
print(f"  ... +{len(selected)-5}")

# ====== Get account ======
resp = requests.get(f'{BASE}/api/v1/accounts/', headers=H)
data = resp.json()
items = data if isinstance(data, list) else data.get('items', data.get('data', {}).get('items', []))
account_id = items[0].get('account_id', items[0].get('id', '')) if items else None
print(f"Account: {account_id}")

# ====== Cancel all old orders ======
resp = requests.get(f'{BASE}/api/v1/orders', params={'limit': 200}, headers=H)
data = resp.json()
old_orders = data if isinstance(data, list) else data.get('items', data.get('data', {}).get('items', []))
print(f"Old orders to cancel: {len(old_orders)}")
for o in old_orders:
    oid = o.get('order_id', o.get('id', ''))
    if oid:
        requests.post(f'{BASE}/api/v1/orders/{oid}/cancel', headers=H)

# ====== Send new orders ======
print(f"\nSending orders for {len(selected)} contracts...")
success, fail = 0, 0
for i, contract in enumerate(selected):
    od = {
        'account_id': account_id,
        'symbol': contract,
        'side': 'buy' if i % 2 == 0 else 'sell',
        'type': 'market',
        'quantity': 1,
        'price': 0,
        'idempotent_key': f'fix_{int(time.time())}_{i:04d}',
    }
    resp = requests.post(f'{BASE}/api/v1/orders', json=od, headers=H)
    if resp.status_code in (200, 201):
        success += 1
    else:
        fail += 1
        if fail <= 5:
            print(f"  FAIL {contract}: {resp.status_code} {resp.text[:80]}")

print(f"Result: {success} success, {fail} failed")

# ====== Check results ======
time.sleep(2)
resp = requests.get(f'{BASE}/api/v1/positions', params={'account_id': account_id}, headers=H)
data = resp.json()
positions = data if isinstance(data, list) else data.get('items', data.get('data', {}).get('items', []))
print(f"Positions after: {len(positions) if positions else 0}")

resp = requests.get(f'{BASE}/api/v1/accounts/{account_id}', headers=H)
acct = resp.json()
print(f"Balance: {acct.get('balance', acct.get('available', '?'))}")

# Order status distribution
resp = requests.get(f'{BASE}/api/v1/orders', params={'limit': 200}, headers=H)
data = resp.json()
all_orders = data if isinstance(data, list) else data.get('items', data.get('data', {}).get('items', []))
statuses = {}
for o in all_orders:
    s = o.get('status', '?')
    statuses[s] = statuses.get(s, 0) + 1
print(f"Order distribution: {statuses}")

# Show a few filled examples
filled = [o for o in all_orders if o.get('status') in ('FILLED', 'filled', '成交')]
if filled:
    print(f"\nFilled examples ({len(filled)} total):")
    for o in filled[:5]:
        print(f"  {o.get('symbol', '?')} {o.get('side')} {o.get('quantity')} @{o.get('price','?')}")
else:
    print("\nNo filled orders - checking why...")
    pending = [o for o in all_orders if o.get('status') == 'pending']
    if pending:
        print(f"  {len(pending)} orders are stuck in 'pending' state")
        print(f"  Examples: {[(p.get('symbol'), p.get('side')) for p in pending[:3]]}")
