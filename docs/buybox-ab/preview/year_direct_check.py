"""The Year panel's button buys straight away (Victor, 28 Nov: the Year card must not show in the buybox
before checkout). /candidate/ at 390: open the side panel, record /cart/update and /cart/add bodies and,
at the moment of the add, what the buybox shows (selected card, Year card shown, dialog open); then a
failed add (the recorder answers 422): the dialog closes and the buybox shows the Year with Shopify's
message. Nothing reaches a cart. Usage: python3 -I year_direct_check.py <page-id> <port> <out.json>"""
import json
import subprocess
import sys
import time
from pathlib import Path

PAGE, PORT, OUT = sys.argv[1], sys.argv[2], Path(sys.argv[3])
URL = f'http://127.0.0.1:{PORT}/candidate/en/products/karmicare-biorhythmic-oral-care-system'
RECORD = r"""((fail) => {
  sessionStorage.removeItem('kcCalls');
  const real = window.fetch;
  const snapshot = () => {
    const box = document.querySelector('.kc-buybox');
    const checked = box.querySelector('input[name=loop_purchase_option]:checked');
    const card = checked && checked.closest('.loop-one-time-purchase-option-position, .loop-subscription-group');
    const year = Array.from(box.querySelectorAll('.loop-subscription-group')).find((g) => /Year/.test(g.textContent) && !g.closest('dialog'));
    return { selected: card ? (card.querySelector('.loop-subscription-group-label, .loop-one-time-purchase-option-label') || {}).textContent : null,
      yearCardShown: !!(year && year.checkVisibility()), dialogOpen: !!(document.querySelector('.kc-buybox dialog.kc-plan-dialog') || {}).open };
  };
  window.fetch = (url, options) => {
    const u = String(url);
    if (u.includes('/cart/add') || u.includes('/cart/update') || u.includes('/cart/change') || u.includes('/cart/clear')) {
      let body = options && options.body;
      try { body = JSON.parse(body); } catch (e) { body = String(body); }
      const calls = JSON.parse(sessionStorage.getItem('kcCalls') || '[]');
      calls.push({ url: u.replace(/^.*\/cart\//, '/cart/'), body: body, buybox: u.includes('/cart/add') ? snapshot() : undefined });
      sessionStorage.setItem('kcCalls', JSON.stringify(calls));
      if (fail && u.includes('/cart/add')) {
        return Promise.resolve(new Response(JSON.stringify({ status: 422, description: 'Only 2 left (test)' }), { status: 422, headers: { 'Content-Type': 'application/json' } }));
      }
      return Promise.resolve(new Response(JSON.stringify({ items: [], attributes: {} }), { status: 200, headers: { 'Content-Type': 'application/json' } }));
    }
    return real(url, options);
  };
  return 1;
})"""


def orca(*args):
    out = subprocess.run(['orca', *args, '--page', PAGE, '--json'], capture_output=True, text=True, timeout=120)
    return json.loads(out.stdout)


def ev(expr):
    for _ in range(4):
        try:
            raw = orca('eval', '--expression', expr)['result']['result']
            return json.loads(raw) if isinstance(raw, str) and raw and raw[0] in '{[' else raw
        except (KeyError, json.JSONDecodeError):
            time.sleep(1.5)
    return None


def load():
    orca('goto', '--url', URL)
    orca('viewport', '--width', '390', '--height', '844', '--mobile')
    for _ in range(6):
        orca('screenshot')
    time.sleep(3)


result = {}
load()
ev(RECORD + '(false)')
ev("document.querySelector('.kc-buybox .kc-plan-link__btn').click()")
time.sleep(0.8)
result['button'] = ev("JSON.stringify({ label: document.querySelector('.kc-plan-dialog__cta .kc-cta-label').textContent, spinner: !!document.querySelector('.kc-plan-dialog__cta .loading__spinner.hidden') })")
ev("document.querySelector('.kc-buybox dialog.kc-plan-dialog .kc-plan-dialog__footer button').click()")
time.sleep(4)
result['buy'] = ev("sessionStorage.getItem('kcCalls')")

load()
ev(RECORD + '(true)')
ev("document.querySelector('.kc-buybox .kc-plan-link__btn').click()")
time.sleep(0.8)
ev("document.querySelector('.kc-buybox dialog.kc-plan-dialog .kc-plan-dialog__footer button').click()")
time.sleep(4)
result['failed add, after'] = ev(
    "JSON.stringify((() => { const box = document.querySelector('.kc-buybox'); const e = box.querySelector('.product-form__error-message-wrapper');"
    " const checked = box.querySelector('input[name=loop_purchase_option]:checked'); const card = checked && checked.closest('.loop-subscription-group');"
    " return { dialogOpen: box.querySelector('dialog.kc-plan-dialog').open, errorShown: !!(e && !e.hidden), error: e && e.textContent.trim(),"
    " selected: card ? (card.querySelector('.loop-subscription-group-label') || {}).textContent : null }; })())")
result['failed add, error in view'] = ev(
    "JSON.stringify((() => { const e = document.querySelector('.kc-buybox .product-form__error-message-wrapper'); const r = e.getBoundingClientRect();"
    " return { top: Math.round(r.top), bottom: Math.round(r.bottom), viewport: innerHeight, inView: r.top >= 0 && r.bottom <= innerHeight }; })())")

# Astra R6: a plan the page cannot buy straight away (canBuy false): no cart request, the dialog closes,
# the Year is chosen in the buybox, the page lock is gone
load()
ev(RECORD + '(false)')
ev("document.querySelector('.kc-buybox .kc-plan-link__btn').click()")
time.sleep(0.8)
ev("(() => { window.__kcCanBuy = window.KCPlanSelect.canBuy; window.KCPlanSelect.canBuy = () => false; return 1; })()")
ev("document.querySelector('.kc-buybox dialog.kc-plan-dialog .kc-plan-dialog__footer button').click()")
time.sleep(1.5)
result['cannot buy straight away'] = ev(
    "JSON.stringify((() => { window.KCPlanSelect.canBuy = window.__kcCanBuy; const box = document.querySelector('.kc-buybox');"
    " const checked = box.querySelector('input[name=loop_purchase_option]:checked'); const card = checked && checked.closest('.loop-subscription-group');"
    " return { cartCalls: JSON.parse(sessionStorage.getItem('kcCalls') || '[]').length, dialogOpen: box.querySelector('dialog.kc-plan-dialog').open,"
    " pageLocked: document.documentElement.classList.contains('kc-plan-dialog-open'),"
    " selected: card ? (card.querySelector('.loop-subscription-group-label') || {}).textContent.trim() : null }; })())")

# Astra R6: back from checkout through the page cache with the dialog still open and its button busy
load()
ev("document.querySelector('.kc-buybox .kc-plan-link__btn').click()")
time.sleep(0.8)
ev("(() => { const b = document.querySelector('.kc-buybox dialog.kc-plan-dialog .kc-plan-dialog__footer button'); b.disabled = true; b.classList.add('loading');"
   " window.dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true })); return 1; })()")
time.sleep(0.6)
result['pageshow from cache'] = ev(
    "JSON.stringify({ dialogOpen: document.querySelector('.kc-buybox dialog.kc-plan-dialog').open,"
    " pageLocked: document.documentElement.classList.contains('kc-plan-dialog-open') })")
for key, value in result.items():
    print(key, json.dumps(value, ensure_ascii=False))
OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False))
