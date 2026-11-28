# ASTRA R7 — R6 fix verification

Reviewed 28 November 2026 on `karmicare/buybox-ab`, HEAD `df782aa`, with fresh context. Scope: `git diff ece4673..df782aa -- assets/loop-widget.js assets/kc-plan-select.js`, the three R6 findings, and their shared purchase callers. Read AGENTS.md, ASTRA-R6.md, NOTES.md result 33 and `preview/year_direct_check.py`; README.md is absent.

**Verdict: ready — 0 P0, 0 P1, 0 P2, 0 nits.** All three R6 findings are resolved within the tested local-preview scope. No additional fix is requested.

## R6 findings

### Selection fallback — resolved

Fix: `assets/loop-widget.js:3229`, shared checks at `assets/kc-plan-select.js:506` and export at `:1482`.

Independently exercised the actual `canBuy()` implementation, not a stub returning false:

- With `window.karmiAddToCart` temporarily unavailable, `canBuy(productId, Year)` returned false. Clicking the panel CTA made no cart request, closed the dialog, opened and selected Year, set the form plan to `712155431293`, and focused the connected Year radio. The page lock cleared and root overflow returned to `visible`. Repeated in popup mode with the same result. A direct call to real `buy()` in this condition resolved to true through `choose()` and made no cart request.
- Removed Year from the selected variant's allocations in page memory while retaining its rendered link. Actual `canBuy()` returned false; the panel CTA made no cart request, closed the dialog, released the lock, and focused the selected Year radio in its expanded card. The form plan remained empty because that variant cannot sell Year. Direct `buy()` resolved to false through its allocation-rejecting selection fallback. The handoff does not make an unavailable allocation purchasable or invent an error; it returns the shopper to the existing buybox controls.

The preflight and `buy()` execute synchronously in the same click turn and share the same checks. The panel no longer relies on `buy()`'s intentionally ambiguous true result to distinguish purchase from selection.

### Back-forward cache lifecycle — resolved

Fix: `assets/loop-widget.js:3049`; existing dialog close cleanup at `:3088`.

For both panel and popup, completed an intercepted successful purchase up to its recorded checkout URL, preserving the real disabled/loading/spinner state. Dispatched `PageTransitionEvent('pageshow', { persisted: true })`: the dialog closed, its close event removed `kc-plan-dialog-open`, root overflow became `visible`, and focus returned to the connected Year link. Opening again rebuilt an enabled CTA with no loading class and a hidden spinner. The closed dialog's discarded CTA can remain busy safely. A non-persisted pageshow left the open busy panel unchanged, as intended.

This is lifecycle-event simulation, not an actual browser Back navigation from checkout. Cleanup assertions were taken after the asynchronous close event settled.

### Mobile rejected-add visibility — resolved

Fix: `assets/loop-widget.js:3238`, especially `:3242`.

At **390 × 844**, with Try once selected and the Year opener scrolled to the viewport center, intercepted a 422 add response containing `Only 2 left (R7 intercepted)`. In both panel and popup, the dialog closed, Year expanded and became the form's selected plan, focus remained on its radio, the page unlocked, and the CTA reset. The original message appeared in the existing buybox alert at **y=412.59–430.59**, fully inside the viewport. No duplicate error region was added.

## Refactor and caller contract

`assets/kc-plan-select.js:506` preserves the previous check order: buybox form; purchase helper; numeric known plan; public-plan enforcement; optional group identity; selected-variant allocation. ID string conversion, trimming, null handling, truthy optional group handling with strict comparison, and acceptance of unknown allocation data (`null`) are unchanged. `canBuy(productId, planId, groupId)` uses the same semantics, with group as its third argument; the panel correctly omits it. The preflight itself does not issue purchase warnings or choose a plan.

Executed the old `buy()` extracted from `ece4673` and the new `buyProblem()`/`buy()` in isolated Node VM contexts against **672 combinations**: valid string/numeric/whitespace IDs, null/undefined/empty/invalid/unknown IDs; omitted/null/empty/matching/mismatching/numeric group arguments; missing product/widget/form/helper; private plans with and without enforcement; rejected/unknown allocations; and both selection results. Traces matched for warning text, fallback and purchase arguments, Promise returns and resolved values. In every case, the new preflight agreed with whether `buy()` invoked the purchase helper. This is a focused function-equivalence test with mocked dependencies, complemented by the real browser paths above.

The successful path still resolves to true after `karmiAddToCart` settles; the fallback still returns `choose()`'s Promise. A handled cart rejection can therefore still resolve to true, as before. `attempt()` continues to inspect disabled state and the buybox error rather than treating that boolean as cart success.

## Regression checks

All cart reads and writes were intercepted by an independently written in-page fetch recorder and mock cart. The real `replaceChoice()` queue, add and attribute sync ran; a wrapper recorded the finish callback's checkout URL and suppressed navigation, marking successful responses `kcNavigating` to retain leaving-page presentation. No real cart or checkout was accessed. The lane probe was read for context, not executed or treated as evidence.

| Path | Observed result |
| --- | --- |
| Panel and popup Year | Main variant `58451672170877`, Year `712155431293`, quantity **3**; `Subscription Name: Year Supply`. |
| Nested kit | Variants `58801117200765`, `58801116840317`, `42732469092534`, each quantity 1, `_welcome_kit: "true"`, `parent_id: 58451672170877`. |
| Purchase transition | Try once remained checked, form selling plan empty and Year card hidden behind the open busy dialog, both while the add was held and after success. Two immediate CTA clicks produced one add. |
| Attributes and events | `Buybox layout: card`; recorded `kc_checkout`, `kc_checkout_year`, `kc_layout_card`; checkout target `/checkout?discount=Welcome%20Kit`. |
| `comparison-table` 60-Day button | Plan `712106115453` × 1 plus nested kit, `60-Day Supply`. |
| `product-compare-plans` buttons | Try once: main variant × 1, no plan or kit; 60-Day: plan × 1 plus kit; Year: plan × 3 plus kit. |
| All four table buttons | Held add: disabled/loading, `aria-busy="true"`, loading status; duplicate click did not add twice. Persisted pageshow reset busy/disabled/loading/status. Rejected add released the button and copied the original error into that table's feedback. |
| Table selection fallback | With the helper unavailable, all three plan buttons selected their plan, made zero cart calls, and released `aria-busy` and loading status. |
| Link rollback `/off/` | Layout `link`, zero Year-link buttons, zero plan dialogs, no linked-plan extras, `linkOpens: "card"`. Direct Year purchase retained the correct contents and recorded `Buybox layout: link` and `kc_layout_link`; persisted pageshow left the page unlocked. |

## Validation and limits

- `node --check` passed for both changed scripts; `git diff --check ece4673..df782aa` passed.
- `shopify theme check --fail-level error`: **exit 0**, 261 files inspected, **19 warnings, no errors**. No baseline edits.
- Served assets matched worktree bytes by SHA-256: `loop-widget.js` = `fab4a115bd5fcfb0897e95d426755db06604c4e52724caf13ee1e063e2f119c6`; `kc-plan-select.js` = `edab2d0082167819485aa8553825965d98e097df20fe5ec69acf2c41029abf49`. `karmi-add-to-cart.js` also matched.
- Local Orca Chromium preview uses captured HTML and local assets/emulated Liquid. Geometry and DOM checks are not screenshot, physical-device, iOS Safari, VoiceOver, authenticated Shopify-render, or live analytics sign-off. Popup configuration and allocation/helper changes existed only in browser memory. No real cart, checkout, admin or theme-editor writes were made.
- This report is the only file written. No theme edits, staging, commits, stash, branch changes or pushes.
