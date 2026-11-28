"""The desk's four low-priority points (task_d6e2b03cd598, 28 Nov), reproduced on the local preview.
1. The (i) sheet reopened while its close is still pending (kc-info-sheet.js closeSheet's 400 ms timer),
   and the same for the plan dialog (it closes through window.KCSheet.close): open at 390, close, reopen
   in the same turn, then wait past 400 ms: is the reopened one still open?
2. A Loop update while the Year panel is open (updateWelcomeKitUI): with 60-Day selected, the panel's own
   Welcome Kit section before and after one update.
3. Loop admin "one-time at bottom" (showOneTimePurchaseOptionAtBottomLoop) in the card layout (/candidate/)
   and the Link layout (/off/): where the one-time option is, whether it shows, and whether the Link
   layout's Try once link still buys one time (cart calls recorded, nothing reaches a cart).
Usage: python3 -I desk_checks.py <page-id> <port> <out.json>"""
import json
import subprocess
import sys
import time
from pathlib import Path

PAGE, PORT, OUT = sys.argv[1], sys.argv[2], Path(sys.argv[3])
URL = 'http://127.0.0.1:{port}/{variant}/en/products/karmicare-biorhythmic-oral-care-system'
PID = '15977093923197'
RECORD = r"""(() => { sessionStorage.removeItem('kcCalls'); const real = window.fetch; window.fetch = (url, o) => { const u = String(url);
  if (/\/cart\/(add|update|change|clear)/.test(u)) { let b = o && o.body; try { b = JSON.parse(b); } catch (e) { b = String(b); }
    const c = JSON.parse(sessionStorage.getItem('kcCalls') || '[]'); c.push({ url: u.replace(/^.*\/cart\//, '/cart/'), body: b }); sessionStorage.setItem('kcCalls', JSON.stringify(c));
    return Promise.resolve(new Response('{"items":[],"attributes":{}}', { status: 200, headers: { 'Content-Type': 'application/json' } })); }
  return real(url, o); }; return 1; })()"""


def orca(*args):
    out = subprocess.run(['orca', *args, '--page', PAGE, '--json'], capture_output=True, text=True, timeout=120)
    return json.loads(out.stdout)


def ev(expr):
    for _ in range(4):
        try:
            raw = orca('eval', '--expression', expr)['result']['result']
            return json.loads(raw) if isinstance(raw, str) and raw and raw[0] in '{[' else raw
        except (KeyError, json.JSONDecodeError, TypeError):
            time.sleep(1.5)
    return None


def load(variant, width):
    orca('goto', '--url', URL.format(port=PORT, variant=variant))
    orca('viewport', '--width', str(width), '--height', '844' if width < 750 else '900', *(['--mobile'] if width < 750 else []))
    for _ in range(6):
        orca('screenshot')
    time.sleep(3)


def frames(n=3):
    for _ in range(n):
        orca('screenshot')


result = {}

# 1a. The (i) sheet: open the first visible (i), close it, reopen it in the same turn
load('candidate', 390)
# Try once is selected on load, so the first (i) that shows is the comparison table's
TIP = "Array.from(document.querySelectorAll('.info-tip')).find((x) => !x.closest('dialog') && x.querySelector('.info-tip-popover') && x.checkVisibility())"
ev(f"(() => {{ const t = {TIP}; t.scrollIntoView({{ block: 'center' }}); t.click(); return 1; }})()")
frames()
ev(f"(() => {{ const s = document.querySelector('dialog.kc-info-sheet'); window.KCSheet.close(s); const t = {TIP}; t.click(); return 1; }})()")
time.sleep(0.2)
result['1 sheet, right after the reopen'] = ev("JSON.stringify({ open: document.querySelector('dialog.kc-info-sheet').open })")
time.sleep(0.8)
frames()
result['1 sheet, 1 s after the reopen'] = ev("JSON.stringify({ open: document.querySelector('dialog.kc-info-sheet').open,"
                                             " pageLocked: document.documentElement.classList.contains('kc-info-sheet-open') })")
orca('eval', '--expression', "(() => { const s = document.querySelector('dialog.kc-info-sheet'); if (s.open) s.close(); return 1; })()")

# 1b. The Year panel on a phone (it closes through KCSheet.close): close and reopen in the same turn
ev("document.querySelector('.kc-buybox .kc-plan-link__btn').click()")
frames()
ev("(() => { const d = document.querySelector('.kc-buybox dialog.kc-plan-dialog'); window.KCSheet.close(d);"
   " document.querySelector('.kc-buybox .kc-plan-link__btn').click(); return 1; })()")
time.sleep(1)
frames()
result['1 panel, 1 s after the reopen'] = ev("JSON.stringify({ open: document.querySelector('.kc-buybox dialog.kc-plan-dialog').open,"
                                             " pageLocked: document.documentElement.classList.contains('kc-plan-dialog-open') })")

# 2. A Loop update while the Year panel is open, 60-Day selected in the buybox
load('candidate', 390)
ev("(() => { const r = Array.from(document.querySelectorAll('.kc-buybox input[name=loop_purchase_option]')).find((x) => x.checkVisibility() &&"
   " /60/.test(((x.closest('.loop-subscription-group') || document).querySelector('.loop-subscription-group-label') || {}).textContent || '')); r.click(); return 1; })()")
time.sleep(1.5)
ev("document.querySelector('.kc-buybox .kc-plan-link__btn').click()")
frames()
count = ("JSON.stringify({ panelKit: document.querySelectorAll('.kc-buybox dialog.kc-plan-dialog[open] .loop-welcome-kit-section').length,"
         " buyboxKit: Array.from(document.querySelectorAll('.loop-welcome-kit-section')).filter((s) => !s.closest('dialog')).length })")
result['2 panel open, before the update'] = ev(count)
# Loop re-renders the selected plan's description (as on its own init): the buybox kit goes with it, and the
# update that follows rebuilds it
ev(f"(() => {{ Array.from(document.querySelectorAll('.loop-welcome-kit-section')).filter((s) => !s.closest('dialog')).forEach((s) => s.remove());"
   f" updateLoopSellingPlanDescriptionUI({{ productId: {PID} }}); return 1; }})()")
time.sleep(0.5)
result['2 panel open, after one Loop update'] = ev(count)

# 3. Loop admin "one-time at bottom", card layout and Link layout
where = ("JSON.stringify((() => { const c = getLoopSubscriptionContainer(" + PID + "); const top = c.querySelector('#loop-one-time-purchase-option-at-top');"
         " const bottom = c.querySelector('#loop-one-time-purchase-option-at-bottom'); const opt = c.querySelector('.loop-one-time-purchase-option');"
         " const link = document.querySelector('#kc-try-once-container-" + PID + " .kc-try-once-btn');"
         " return { optionIn: opt ? (top.contains(opt) ? 'top' : bottom && bottom.contains(opt) ? 'bottom' : 'elsewhere') : 'none',"
         " optionShown: !!(opt && opt.checkVisibility()), tryOnceLinkShown: !!(link && link.checkVisibility()) }; })())")
for variant in ('candidate', 'off'):
    load(variant, 1440)
    result[f'3 {variant}, as loaded'] = ev(where)
    ev(f"(() => {{ showOneTimePurchaseOptionAtBottomLoop({PID}); injectOrUpdateKcTryOnceLink({PID}, findSelectedVariantLoop({PID})); return 1; }})()")
    time.sleep(0.5)
    result[f'3 {variant}, one-time at bottom'] = ev(where)
    if variant == 'off':
        ev(RECORD)
        ev(f"document.querySelector('#kc-try-once-container-{PID} .kc-try-once-btn').click()")
        time.sleep(3)
        result['3 off, one-time at bottom, Try once link buys'] = ev("sessionStorage.getItem('kcCalls')")

# 4. Settings parsing: the live extras as they are, then a translation without the ID prefix and ID lists
# separated by spaces and new lines (the extras JSON swapped in the page, then put back)
load('candidate', 1440)
parse = (f"JSON.stringify((() => {{ const e = kcPlanExtras({PID}); return {{ badges: e.badges, asLink: e.asLink, compareOnce: e.compareOnce,"
         f" panel: Object.fromEntries(Object.entries(e.panelText).map(([k, v]) => [k, (v.heading ? v.heading + ' | ' : '') + v.text.slice(0, 30)])),"
         f" warned: !!window.kcPlanExtrasWarned }}; }})())")
result['4 as published'] = ev(parse)
ev(f"(() => {{ const el = document.querySelector('#kc-plan-extras-{PID}'); window.__kcExtras = el.textContent; const d = JSON.parse(el.textContent);"
   f" d.badges = 'Meest gekozen\\n712106115453: Meest gekozen'; d.panelText = 'Je tandarts ziet je.'; d.asLink = '712155431293 712106115453';"
   f" d.compareOnce = '712106115453\\n712155431293'; el.textContent = JSON.stringify(d); return 1; }})()")
result['4 a translation without the ID, IDs by space and new line'] = ev(parse)
ev(f"(() => {{ document.querySelector('#kc-plan-extras-{PID}').textContent = window.__kcExtras; return 1; }})()")

for key, value in result.items():
    print(key, json.dumps(value, ensure_ascii=False))
OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False))
