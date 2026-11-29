// The header button on the product page it points to (sections/header.liquid sets data-kc-header-plans
// there; option A of docs/pdp/HEADER-CTA-PROPOSALS.md, Victor 29 Nov). A link to the page the visitor is
// on only reloaded it. Here it brings the plan cards into view and puts focus on the chosen plan, with
// the same function as the sticky bar's Change (window.KCPlans.reveal, snippets/sticky-cart-block.liquid).
// It is away (hidden and inert) once the plan cards are on screen or above it: then the plan cards, the
// buybox button, the sticky bar or a later section with its own button carries the action, and two buy
// buttons are never on screen at once. Every one of those sits at or below the plan cards, so "the plan
// cards are still entirely below the screen" is the one moment the header button is the way to begin.
// Without JavaScript the link goes to the buybox column (#kc-buybox).
(() => {
  if (window.KCHeaderCta) return;
  window.KCHeaderCta = true;

  const AWAY = 'kc-cta--away';
  let link = null;
  let frame = 0;
  let resizeObserver = null;

  // What the header button stands in for: the plan cards once Loop shows them, else the buybox button,
  // else the buybox column
  function target() {
    const fieldset = document.getElementById('loop-selling-plan-fieldset');
    if (fieldset && fieldset.getClientRects().length) return fieldset;
    const button = document.querySelector('.product__info-container .product-form__submit');
    if (button && button.getClientRects().length) return button;
    return document.getElementById('kc-buybox');
  }

  function setAway(away) {
    if (!link || link.classList.contains(AWAY) === away) return;
    // A focused button does not vanish under the keyboard; it goes once focus leaves it
    if (away && document.activeElement === link) return;
    link.classList.toggle(AWAY, away);
    link.inert = away;
    if (away) {
      link.setAttribute('aria-hidden', 'true');
      link.setAttribute('tabindex', '-1');
    } else {
      link.removeAttribute('aria-hidden');
      link.removeAttribute('tabindex');
    }
  }

  function update() {
    frame = 0;
    if (!link || !link.isConnected) return;
    const plans = target();
    const bar = document.querySelector('.sticky-cta.is-visible');
    const below = !!plans && plans.getBoundingClientRect().top >= window.innerHeight;
    setAway(!below || !!bar);
    // From here on the stylesheet follows kc-cta--away (desktop keeps the button out until now)
    link.classList.add('kc-cta--ready');
  }

  function schedule() {
    if (!frame) frame = requestAnimationFrame(update);
  }

  // Hotjar only exists with analytics consent (snippets/kc-hotjar-consent.liquid); without it, or when
  // it fails, nothing happens
  function track() {
    if (typeof window.hj !== 'function') return;
    try {
      window.hj('event', 'kc_header_to_plans');
    } catch (e) {
      /* the shortcut works without the event */
    }
  }

  function onClick(event) {
    const reveal = window.KCPlans && window.KCPlans.reveal;
    // Without the sticky bar's script the anchor (#kc-buybox) does the job
    if (typeof reveal !== 'function') return;
    event.preventDefault();
    track();
    if (!reveal()) {
      const column = document.getElementById('kc-buybox');
      if (column) column.scrollIntoView({ block: 'start' });
    }
    schedule();
  }

  function init() {
    const next = document.querySelector('.header__cta-btn[data-kc-header-plans]');
    if (next === link) return schedule();
    if (link) {
      link.removeEventListener('click', onClick);
      link.removeEventListener('focusout', schedule);
    }
    link = next;
    if (!link) return;
    link.addEventListener('click', onClick);
    link.addEventListener('focusout', schedule);
    // Loop renders the plan cards late and the page grows without a scroll: watch the buybox column
    resizeObserver?.disconnect();
    const column = document.getElementById('kc-buybox');
    if (column && window.ResizeObserver) {
      resizeObserver = new ResizeObserver(schedule);
      resizeObserver.observe(column);
    }
    update();
  }

  window.addEventListener('scroll', schedule, { passive: true });
  window.addEventListener('resize', schedule, { passive: true });
  window.addEventListener('pageshow', schedule);
  // The sticky bar shows and hides on its own clock (snippets/sticky-cart-block.liquid)
  document.addEventListener('transitionend', (event) => {
    if (event.target && event.target.classList && event.target.classList.contains('sticky-cta')) schedule();
  });
  // Theme editor: the header or the product section is reloaded
  document.addEventListener('shopify:section:load', init);

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
