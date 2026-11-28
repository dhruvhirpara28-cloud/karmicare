"""The (i) hover popovers inside the Year plan dialog on desktop (Victor, 28 Nov: they ran off the panel).
For /candidate/ (side panel) and /popup/ at 1440, 1024 and 800, EN and NL: every (i) in the open dialog,
its popover's box as it shows on hover (forced open with the hover's own styles) against the box that
clips it (the dialog body, inside the viewport), once at the top of the content and once with the (i)
scrolled to just under the title bar. Then one real mouse hover with a screenshot.
Usage: python3 -I tip_edge_check.py <page-id> <port> <shots> <out.json>"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

PAGE, PORT, SHOTS, OUT = sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
URL = 'http://127.0.0.1:{port}/{variant}/{lang}/products/karmicare-biorhythmic-oral-care-system'
# Opens each tip as a hover would (the hover rule's state via .kc-tip-probe), measures, closes it again
MEASURE = r"""JSON.stringify((() => {
  const d = document.querySelector('.kc-buybox dialog.kc-plan-dialog[open]'); if (!d) return null;
  const body = d.querySelector('.kc-plan-dialog__body'); const header = d.querySelector('.kc-plan-dialog__header');
  if (!document.getElementById('kc-tip-probe')) { const s = document.createElement('style'); s.id = 'kc-tip-probe';
    s.textContent = '.kc-tip-probe .info-tip-popover { opacity: 1 !important; visibility: visible !important; transition: none !important; }'; document.head.appendChild(s); }
  const clip = (() => { const b = body.getBoundingClientRect(); return { left: Math.max(b.left, 0), right: Math.min(b.right, innerWidth), top: Math.max(header ? header.getBoundingClientRect().bottom : b.top, 0), bottom: Math.min(b.bottom, innerHeight) }; })();
  const read = (tip, where) => { tip.dispatchEvent(new PointerEvent('pointerover', { bubbles: true })); tip.classList.add('kc-tip-probe', 'active-tip');
    const pop = tip.querySelector('.info-tip-popover'); const p = pop.getBoundingClientRect(); const i = tip.querySelector('.info-icon').getBoundingClientRect();
    const arrow = getComputedStyle(pop, '::after'); const arrowCentre = p.left + pop.clientLeft + parseFloat(arrow.left);
    tip.classList.remove('kc-tip-probe', 'active-tip');
    return { where, popover: [Math.round(p.left), Math.round(p.top), Math.round(p.right), Math.round(p.bottom)], placed: tip.classList.contains('kc-tip-placed'), below: tip.classList.contains('kc-tip-below'),
      fits: p.left >= clip.left - 0.5 && p.right <= clip.right + 0.5 && p.top >= clip.top - 0.5 && p.bottom <= clip.bottom + 0.5,
      overflow: { left: Math.round(Math.max(0, clip.left - p.left)), right: Math.round(Math.max(0, p.right - clip.right)), top: Math.round(Math.max(0, clip.top - p.top)), bottom: Math.round(Math.max(0, p.bottom - clip.bottom)) },
      iconShown: i.top >= clip.top && i.bottom <= clip.bottom, clearOfIcon: p.bottom <= i.top || p.top >= i.bottom, arrowOnIcon: arrow.display === 'none' || Math.abs(arrowCentre - (i.left + i.width / 2)) <= 2 }; };
  const tips = Array.from(d.querySelectorAll('.info-tip')).filter((t) => t.checkVisibility() && t.querySelector('.info-tip-popover'));
  return { clip: [Math.round(clip.left), Math.round(clip.top), Math.round(clip.right), Math.round(clip.bottom)], tips: tips.map((tip) => {
    const name = (tip.parentElement.textContent || '').replace(/\s+/g, ' ').replace(tip.textContent.replace(/\s+/g, ' '), '').trim().slice(0, 40);
    body.scrollTop = 0; const top = read(tip, 'content top');
    const hb = header ? header.getBoundingClientRect().bottom : body.getBoundingClientRect().top;
    body.scrollTop += tip.getBoundingClientRect().top - hb - 4; const under = read(tip, 'just under the title bar');
    body.scrollTop = 0; return { name, top, under }; }) };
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


def open_dialog(variant, lang, width):
    orca('goto', '--url', URL.format(port=PORT, variant=variant, lang=lang))
    orca('viewport', '--width', str(width), '--height', '900')
    for _ in range(6):
        orca('screenshot')
    time.sleep(3)
    ev("document.querySelector('.kc-buybox .kc-plan-link__btn').click()")
    # Frames only advance on a screenshot: let the panel's slide-in finish
    for _ in range(4):
        orca('screenshot')
    time.sleep(0.8)


result = {}
for variant in ('candidate', 'popup'):
    for lang in ('en', 'nl'):
        for width in (1440, 1024, 800):
            open_dialog(variant, lang, width)
            got = ev(MEASURE)
            key = f'{variant} {lang} {width}'
            result[key] = got
            reads = [(t['name'], r) for t in (got or {}).get('tips', []) for r in (t['top'], t['under'])]
            bad = [(name, r['where'], r['overflow'], r['clearOfIcon'], r['arrowOnIcon']) for name, r in reads
                   if r['iconShown'] and not (r['fits'] and r['clearOfIcon'] and r['arrowOnIcon'])]
            below = [(name, r['where']) for name, r in reads if r.get('below')]
            print(key, 'tips', len((got or {}).get('tips', [])), 'not right:', json.dumps(bad, ensure_ascii=False), 'below:', json.dumps(below, ensure_ascii=False))

# One real hover on the NL check-up pill in the side panel at 1440, as in Victor's screenshot
open_dialog('candidate', 'nl', 1440)
point = ev("JSON.stringify((() => { const d = document.querySelector('.kc-buybox dialog.kc-plan-dialog[open]');"
           " const tip = Array.from(d.querySelectorAll('.kc-return_care .info-tip, .info-tip')).filter((t) => t.checkVisibility())[1];"
           " tip.scrollIntoView({ block: 'center' }); const r = tip.querySelector('.info-icon').getBoundingClientRect();"
           " return { x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2) }; })())")
time.sleep(0.5)
orca('mouse', 'move', '--x', str(point['x']), '--y', str(point['y']))
time.sleep(0.6)
orca('screenshot')
shutil.copy(orca('screenshot')['result']['path'], SHOTS / 'candidate-nl-1440-panel-tip-hover.png')
OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False))
