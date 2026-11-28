"""The Year panel's receipt (Victor, 28 Nov): Total today in the footer, on a phone with a chevron that
opens the Care Credit, Check-up Reward and Welcome Kit rows, from 750 px all rows above the button. At 390
and 1440 (EN, NL): the values against the buybox receipt with the Year selected, the chevron's state, the
body's room for the footer, and the buybox receipt unchanged for Try once and 60-Day. Screenshots.
Usage: python3 -I receipt_check.py <page-id> <port> <shots> <out.json>"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

PAGE, PORT, SHOTS, OUT = sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
URL = 'http://127.0.0.1:{port}/candidate/{lang}/products/karmicare-biorhythmic-oral-care-system'
READ = r"""(sel) => { const r = document.querySelector(sel); if (!r) return null; const vis = (e) => !!e && e.checkVisibility();
  const rows = Array.from(r.querySelectorAll('.kc-reward-row')).filter(vis).map((x) => x.innerText.replace(/\s+/g, ' ').replace(/ i /, ' ').trim());
  return { rows, total: r.querySelector('.kc-pricing-summary__label').textContent.trim() + ' ' + r.querySelector('.kc-pricing-summary__price').textContent.trim(),
    sub: r.querySelector('.kc-pricing-summary__per-brushing').textContent.trim() + ' ' + r.querySelector('.kc-pricing-summary__interval').textContent.trim() }; }"""
PANEL = r"""JSON.stringify((() => { const d = document.querySelector('.kc-buybox dialog.kc-plan-dialog[open]'); const r = d.querySelector('.kc-plan-dialog__receipt');
  const t = d.querySelector('.kc-plan-dialog__receipt-toggle'); const body = d.querySelector('.kc-plan-dialog__body'); const footer = d.querySelector('.kc-plan-dialog__footer');
  return Object.assign((%s)('.kc-buybox dialog.kc-plan-dialog[open] .kc-plan-dialog__receipt'), { toggleShown: !!t && t.checkVisibility(), expanded: t && t.getAttribute('aria-expanded'),
    toggleName: t && document.getElementById(t.getAttribute('aria-labelledby')).textContent.trim(), footerHeight: Math.round(footer.offsetHeight),
    bodyPaddingBottom: getComputedStyle(body).paddingBottom, ctaBelowReceipt: r.compareDocumentPosition(d.querySelector('.kc-plan-dialog__cta')) === 4 }); })())""" % READ
BUYBOX = "JSON.stringify((%s)('.kc-buybox .kc-pricing-summary[id^=\"kc-pricing-summary-\"]'))" % READ
RADIO = "(() => { const r = Array.from(document.querySelectorAll('.kc-buybox input[name=loop_purchase_option]')).find((x) => %s); r.click(); return 1; })()"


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


def view(width):
    orca('viewport', '--width', str(width), '--height', '844' if width < 750 else '900', *(['--mobile'] if width < 750 else []))


def shot(name, width):
    view(width)
    orca('screenshot')
    shutil.copy(orca('screenshot')['result']['path'], SHOTS / name)


result = {}
for lang in ('en', 'nl'):
    for width in (390, 1440):
        orca('goto', '--url', URL.format(port=PORT, lang=lang))
        view(width)
        for _ in range(6):
            orca('screenshot')
        time.sleep(3)
        key = f'{lang} {width}'
        result[f'{key} buybox, Try once'] = ev(BUYBOX)
        ev("document.querySelector('.kc-buybox .kc-plan-link__btn').click()")
        time.sleep(0.8)
        result[f'{key} panel'] = ev(PANEL)
        shot(f'candidate-{lang}-{width}-day-panel-receipt.png', width)
        if width < 750:
            ev("document.querySelector('.kc-buybox dialog.kc-plan-dialog[open] .kc-plan-dialog__receipt-toggle').click()")
            time.sleep(0.5)
            result[f'{key} panel opened'] = ev(PANEL)
            shot(f'candidate-{lang}-{width}-day-panel-receipt-open.png', width)
        ev("document.querySelector('.kc-buybox dialog.kc-plan-dialog .kc-plan-dialog__close').click()")
        time.sleep(0.6)
        # The buybox receipt with the Year selected: the panel must say the same
        label = "((x.closest('.loop-subscription-group') || document).querySelector('.loop-subscription-group-label') || {}).textContent || ''"
        ev(RADIO % f"/Year|jaar|année/i.test({label})")
        time.sleep(1)
        result[f'{key} buybox, Year selected'] = ev(BUYBOX)
        ev(RADIO % f"x.checkVisibility() && /60/.test({label})")
        time.sleep(1)
        result[f'{key} buybox, 60-Day selected'] = ev(BUYBOX)
for key, value in result.items():
    print(key, json.dumps(value, ensure_ascii=False))
OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False))
