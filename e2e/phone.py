"""Opens every screen and form at phone widths and reports anything wider than the screen or too small to tap."""
import json
import os
import urllib.request
import uuid

from playwright.sync_api import expect, sync_playwright

URL = os.environ.get('APP_URL', 'http://localhost:5173')
SHOTS = os.environ.get('SCREENSHOTS')
ID = uuid.uuid4().hex[:8]
EMAIL, PASSWORD = f'phone-{ID}@example.com', 'password123'
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
token = None


def call(path, body=None):
    headers = {'Content-Type': 'application/json', 'Idempotency-Key': str(uuid.uuid4())}
    if token:
        headers['Authorization'] = f'Bearer {token}'
    data = json.dumps(body).encode() if body else None
    return json.load(opener.open(urllib.request.Request(f'{URL}/api{path}', data, headers)))


def sample_data():
    """A company with long names and big numbers, the hardest case for a narrow screen."""
    global token
    token = call('/auth/register', {'organization_name': 'Phone Test', 'full_name': 'Administrator With A Long Name',
                                    'email': EMAIL, 'password': PASSWORD})['token']
    wh = call('/warehouses', {'code': 'AMD', 'name': 'Ahmedabad Central Distribution Warehouse', 'capacity': '1000000'})['id']
    loc = call('/locations', {'warehouse_id': wh, 'code': 'COLD', 'name': 'Cold storage section B', 'capacity': '500000'})['id']
    unit = call('/lookups')['units'][0]['id']
    product = call('/products', {'sku': 'RICE-PREMIUM-25KG', 'name': 'Premium aged basmati rice long grain', 'unit_id': unit,
                                 'reorder_point': '900000', 'unit_cost': '12345', 'category': 'Grains and pulses'})['id']
    lines = [{'product_id': product, 'quantity': '123456.5'}]
    call('/stock/actions/receive', {'location_id': loc, 'items': lines})
    main = next(x['id'] for x in call('/lookups')['locations'] if x['is_main'])
    part = [{'product_id': product, 'quantity': '1000', 'unit_price': '12345.75'}]
    call('/transfers', {'from_location_id': loc, 'to_location_id': main, 'items': part})
    supplier = call('/suppliers', {'name': 'Shree Agro Traders and Sons', 'email': 'orders@shreeagrotraders.example.com'})['id']
    for _ in range(2):
        order = call('/purchases', {'supplier_id': supplier, 'warehouse_id': wh, 'items': part})['id']
    call(f'/purchases/{order}/approve', {'x': 1})
    for _ in range(2):
        sale = call('/sales', {'customer_name': 'Mahalaxmi Provision Stores', 'items': part})['id']
    call(f'/sales/{sale}/reserve', {'x': 1})
    call('/counts', {'location_id': loc})
    # an over-full location, so its warning is checked too
    tiny = call('/locations', {'warehouse_id': wh, 'code': 'TINY', 'name': 'Small overflow shelf area', 'capacity': '10'})['id']
    count = call('/counts', {'location_id': tiny})['id']
    call(f'/counts/{count}/submit', {'items': [{'product_id': product, 'counted_qty': '98765.5'}]})
    call(f'/counts/{count}/approve', {'x': 1})
    call('/writeoffs', {'location_id': loc, 'kind': 'damage', 'reason': 'Water damage during monsoon', 'items': part})


# Elements that stick out of the screen. Anything inside a sideways-scrolling box is allowed.
TOO_WIDE = """() => {
  const scrolls = e => { for (let p = e.parentElement; p; p = p.parentElement)
    if (['auto', 'scroll', 'hidden'].includes(getComputedStyle(p).overflowX)) return true; return false }
  return [...document.querySelectorAll('body *')].filter(e => { const r = e.getBoundingClientRect()
    return r.width > 1 && (r.right > innerWidth + 1 || r.left < -1) && !scrolls(e) })
    .slice(0, 4).map(e => e.tagName + '.' + String(e.className).slice(0, 40) + ' ' + (e.textContent || '').slice(0, 30))
}"""
SPILL = """() => [...document.querySelectorAll('main b, main h1, main h2, main button, main td, main p')]
  .filter(e => e.clientWidth > 0 && e.scrollWidth > e.clientWidth + 1 && !e.closest('.sr-only'))
  .slice(0, 4).map(e => e.tagName + ' ' + (e.textContent || '').slice(0, 30))"""
SPILL_CARD = """() => [...document.querySelectorAll('main b')].filter(e => { const card = e.closest('.rise'); return card &&
  e.firstElementChild?.getBoundingClientRect().right > card.getBoundingClientRect().right }).map(e => e.textContent)"""
SMALL = """() => [...document.querySelectorAll('main button, main a, main select, main input:not([type=radio]):not([type=checkbox]), header button')]
  .filter(e => { const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1 && r.height < 36 })
  .slice(0, 5).map(e => e.tagName + ' ' + Math.round(e.getBoundingClientRect().height) + 'px ' + (e.textContent || e.getAttribute('aria-label') || '').slice(0, 30))"""

# address, buttons to press first
SCREENS = [('/', []), ('/stock', ['By location']), ('/receipts', []), ('/deliveries', []), ('/adjustments', []),
           ('/transfers', ['New transfer', 'Receive']), ('/counts', []), ('/approvals', []),
           ('/movements', []), ('/purchases', ['New purchase order', 'Suppliers', 'Receive', 'Edit']), ('/sales', ['New sales order', 'Dispatch', 'Edit']),
           ('/reports', []), ('/reports?report=stock', []), ('/reports?report=movements', []),
           ('/products', ['Import from CSV']), ('/products/new', []), ('/warehouses', []), ('/warehouses/new', []),
           ('/warehouses/locations', ['See contents']), ('/warehouses/locations/new', []),
           ('/users', ['Add user']), ('/activity', []), ('/account', [])]

sample_data()
problems = []
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None)
    page = browser.new_page(viewport={'width': 360, 'height': 740}, has_touch=True, is_mobile=True)
    page.on('pageerror', lambda e: problems.append(str(e)))
    page.goto(URL)
    page.get_by_label('Email', exact=True).fill(EMAIL)
    page.get_by_label('Password', exact=True).fill(PASSWORD)
    page.get_by_role('button', name='Log in to WareMind').click()
    expect(page.get_by_role('heading', name='Dashboard')).to_be_visible()

    def check(name):
        page.wait_for_timeout(700)
        for width in (320, 360, 768):
            page.set_viewport_size({'width': width, 'height': 740})
            page.wait_for_timeout(150)
            for found in page.evaluate(TOO_WIDE):
                problems.append(f'{name} @{width} too wide: {found}')
            for found in page.evaluate(SPILL) + page.evaluate(SPILL_CARD):
                problems.append(f'{name} @{width} text spills: {found}')
        page.set_viewport_size({'width': 360, 'height': 740})
        for found in page.evaluate(SMALL):
            problems.append(f'{name} small: {found}')
        if SHOTS:
            page.screenshot(path=f'{SHOTS}/phone_{name}.png', full_page=True)

    for address, presses in SCREENS:
        name = address.strip('/').replace('?report=', '_') or 'overview'
        for i, button in enumerate([None, *presses]):
            page.goto(URL + address)
            page.wait_for_load_state('networkidle')
            if button:
                page.get_by_role('button', name=button, exact=True).first.click()
            check(f'{name}_{i}')
    page.goto(URL + '/account')
    page.get_by_label('Current password').last.fill(PASSWORD)
    page.get_by_role('button', name='Create code').click()
    expect(page.get_by_text('It is not shown again')).to_be_visible()
    check('recovery_code')
    page.goto(URL)
    page.get_by_role('button', name='Menu', exact=True).click()
    check('menu')
    page.get_by_role('button', name='Customise menu').click()
    check('customise')
    page.goto(URL)
    page.get_by_role('button', name='Notifications').click()
    check('notifications')
    page.evaluate('localStorage.clear()')
    page.goto(URL)
    page.get_by_role('button', name='Forgot password?').click()
    check('forgot_password')
    browser.close()

for line in sorted(set(problems)):
    print(line)
print(f'{len(set(problems))} phone problems')
raise SystemExit(1 if problems else 0)
