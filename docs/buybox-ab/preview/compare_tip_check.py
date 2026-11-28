"""The comparison table's (i) popovers on desktop and tablet (Victor, 28 Nov: hover tooltips ran off the
screen; the page sweep after result 39 found the Year column's "2× a year"). /candidate/ EN and NL at
1440, 1280, 1024, 900 and 800: every (i) in the table, forced open with the hover's look, against the
viewport and every ancestor that clips it (the table's scroll strip included), with the strip scrolled so
the (i) is in view; the arrow's place against the (i). Usage: python3 -I compare_tip_check.py <page-id> <port> <out.json>"""
import json
import subprocess
import sys
import time
from pathlib import Path

PAGE, PORT, OUT = sys.argv[1], sys.argv[2], Path(sys.argv[3])
URL = 'http://127.0.0.1:{port}/candidate/{lang}/products/karmicare-biorhythmic-oral-care-system'
MEASURE = r"""JSON.stringify((() => {
  if (!document.getElementById('kc-tip-probe')) { const s = document.createElement('style'); s.id = 'kc-tip-probe';
    s.textContent = '.kc-tip-probe .info-tip-popover { display: block !important; opacity: 1 !important; visibility: visible !important; transition: none !important; }'; document.head.appendChild(s); }
  const clipOf = (el) => { const r = { left: 0, right: document.documentElement.clientWidth, by: 'viewport' }; let a = el.parentElement;
    while (a && a !== document.body) { const cs = getComputedStyle(a); if (/(auto|scroll|hidden|clip)/.test(cs.overflowX)) { const b = a.getBoundingClientRect();
      const left = b.left + a.clientLeft, right = b.left + a.clientLeft + a.clientWidth; if (left > r.left) { r.left = left; r.by = a.className.toString().slice(0, 40); } if (right < r.right) { r.right = right; r.by = a.className.toString().slice(0, 40); } } a = a.parentElement; }
    return r; };
  return Array.from(document.querySelectorAll('.plan-compare--kc .info-tip')).filter((t) => t.checkVisibility() && t.querySelector('.info-tip-popover')).map((t) => {
    t.scrollIntoView({ block: 'center', inline: 'nearest' });
    t.dispatchEvent(new PointerEvent('pointerover', { bubbles: true })); t.classList.add('kc-tip-probe', 'active-tip');
    const pop = t.querySelector('.info-tip-popover'); const p = pop.getBoundingClientRect(); const i = (t.querySelector('.info-icon') || t).getBoundingClientRect();
    const arrow = getComputedStyle(pop, '::after'); const c = clipOf(pop);
    const shift = arrow.transform.startsWith('matrix(') ? parseFloat(arrow.transform.slice(7).split(',')[4]) : 0;
    const arrowCentre = arrow.display === 'none' ? null : p.left + pop.clientLeft + parseFloat(arrow.left) + parseFloat(arrow.marginLeft || 0) + shift + parseFloat(arrow.borderLeftWidth || 6);
    t.classList.remove('kc-tip-probe', 'active-tip');
    const name = (t.closest('.pc-cell, .pc-lcell, .pc-hcell') || t.parentElement).textContent.replace(/\s+/g, ' ').trim().slice(0, 30);
    return { name, col: (t.closest('.pc-col') || {}).dataset ? t.closest('.pc-col').dataset.plan || 'label' : '', iconX: Math.round(i.left + i.width / 2),
      popover: [Math.round(p.left), Math.round(p.right)], clip: [Math.round(c.left), Math.round(c.right)], by: c.by,
      fits: p.left >= c.left - 0.5 && p.right <= c.right + 0.5, arrowShown: arrow.display !== 'none',
      arrowOffIcon: arrowCentre === null ? null : Math.round(arrowCentre - (i.left + i.width / 2)) }; });
})())"""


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


result = {}
for lang in ('en', 'nl'):
    for width in (1440, 1280, 1024, 900, 800):
        orca('goto', '--url', URL.format(port=PORT, lang=lang))
        orca('viewport', '--width', str(width), '--height', '900')
        for _ in range(6):
            orca('screenshot')
        time.sleep(3)
        got = ev(MEASURE) or []
        result[f'{lang} {width}'] = got
        print(lang, width, 'tips', len(got), 'off:', json.dumps([(t['name'], t['col'], t['popover'], t['clip'], t['by']) for t in got if not t['fits']], ensure_ascii=False),
              'arrow vs (i) px:', json.dumps([(t['name'][:12], t['arrowOffIcon']) for t in got], ensure_ascii=False))
OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False))
