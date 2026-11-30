// The header button on the product page it points to (sections/header.liquid sets data-kc-header-plans
// there; option A of docs/pdp/HEADER-CTA-PROPOSALS.md). A link to the page the visitor is on only
// reloaded it. Here it brings the plan cards into view and puts focus on the chosen plan, with the same
// function as the sticky bar's Change (window.KCPlans.reveal, snippets/sticky-cart-block.liquid).
// The button stays in the header the whole time, on every width (Victor, 30 Nov: "never hidden").
// Without JavaScript the link goes to the buybox column (#kc-buybox).
(() => {
  if (window.KCHeaderCta) return;
  window.KCHeaderCta = true;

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

  // One listener on the document: it also serves a header the theme editor reloads
  document.addEventListener('click', (event) => {
    const link = event.target.closest && event.target.closest('.header__cta-btn[data-kc-header-plans]');
    if (!link) return;
    const reveal = window.KCPlans && window.KCPlans.reveal;
    // Without the sticky bar's script the anchor (#kc-buybox) does the job
    if (typeof reveal !== 'function') return;
    event.preventDefault();
    track();
    if (!reveal()) {
      const column = document.getElementById('kc-buybox');
      if (column) column.scrollIntoView({ block: 'start' });
    }
  });
})();
