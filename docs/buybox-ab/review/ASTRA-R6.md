# ASTRA R6 — Year dialog direct purchase

Reviewed 28 November 2026 on `karmicare/buybox-ab`, HEAD `ece4673b697915d0e55a6492c88a41eb6805ec27`, against R5's `9de5fd9`. Read AGENTS.md, ASTRA-R1 through R5, and NOTES.md result 32. README.md is absent. Scope: the new Year dialog CTA and its shared purchase dependencies; the template's one-time CTA copy change has no purchase-logic effect. The unrelated merged `locales/nl.json` line is excluded.

**Verdict: ready with fixes — 0 P0, 0 P1, 3 P2, 0 nits.** Purchase contents match the buybox Year CTA. Fix the two new dialog lifecycle gaps and the mobile failure-visibility gap below. The latter is a retained limitation of selecting the expanded card on failure, not a newly introduced cart-payload defect.

## Findings

### P2 — `buy()`'s selection fallback leaves the shopper inside the modal

**Location:** `assets/loop-widget.js:3223`; fallback contract at `assets/kc-plan-select.js:511`–526.

The completion handler closes the dialog only when the buybox error wrapper is unhidden. `buy()` also returns `choose()` when it cannot purchase, and that branch does not write an error. Its boolean result does not distinguish a successful selection fallback from a completed purchase; `karmiAddToCart` failures also ultimately resolve `buy()` to true.

**Reproduction:** in page memory, remove Year `712155431293` from the selected variant's allocations, leaving the already-rendered Year link available; open the panel and press its CTA. The real `buy()`/`choose()` code makes zero cart requests, leaves Try once selected, and returns with the dialog open, scroll lock active, button enabled, and no visible explanation. Repeated clicks cannot buy. Separately, temporarily making `karmiAddToCart` unavailable exercises a successful `choose()` fallback: Year becomes selected behind the still-open modal and its opener disappears, again without an error. This contradicts the intended fallback to an accessible buybox.

**Suggested fix:** expose an explicit purchase outcome from `buy()` (purchase attempted, selection fallback, unavailable/error) and handle selection/unavailable outcomes in the dialog. Close and restore usable focus when handing off to the buybox; if selection itself is impossible, expose an existing suitable error message rather than silently leaving the CTA apparently actionable. Do not infer all outcomes solely from the shared error wrapper, or from the present boolean return value.

### P2 — Returning through the back-forward cache leaves the dialog CTA disabled

**Location:** `assets/loop-widget.js:3223`; busy state at `assets/karmi-add-to-cart.js:7`–11 and `:145`; existing restoration handlers at `assets/kc-plan-select.js:1419` and `snippets/custom-button-script.liquid:59`.

The successful path intentionally preserves the open modal and disabled/loading button until navigation. Unlike the buybox and comparison buttons, this dynamically created CTA has no `pageshow` restoration. It is neither one of the custom-button snippet's captured buttons nor registered in the comparison tables' `busyButtons` set.

**Reproduction:** after an intercepted successful panel purchase reaches its checkout URL, dispatch `new PageTransitionEvent('pageshow', {persisted:true})`. Before and after: dialog open, `kc-plan-dialog-open` present, CTA disabled with `loading`, spinner visible. A normal `.click()` on the disabled CTA does nothing. The same disabled-state result occurs in popup mode. Closing and reopening the dialog rebuilds a usable button, but the shopper must discover that workaround.

This is an independent lifecycle-event simulation plus source verification, **not an actual checkout/Back navigation**; no checkout was opened. On a cache-restored page, these retained DOM states have no handler that clears them.

**Suggested fix:** on persisted `pageshow`, reset the dialog CTA's disabled/loading/spinner state, or close the restored dialog and restore focus/scroll state consistently. Reuse the existing purchase-button reset convention and test both panel and popup.

### P2 — A rejected add unhides the error below the mobile viewport

**Location:** `assets/loop-widget.js:3226`–3229; local `choose()` at `:2586`–2591.

**Reproduction:** at 390 × 844, start on Try once, bring the Year link to the middle of the viewport, open the panel, and return an intercepted 422 with Shopify-style description `Only 2 left (R6 intercepted)`. The new handler correctly closes the dialog, selects and expands Year, resets the button, releases the page lock, and focuses the Year radio. However, selection expands the card above the error while `radio.focus({preventScroll:true})` preserves the previous scroll position. Independently repeated: scrollY remains 1027 and the error's viewport bounds are y=1042.59–1060.59, entirely below the 844 px viewport. The shopper sees the expanded card but must scroll to discover why the purchase stopped.

The message is present and unhidden in the existing alert region; this is a **visual discoverability failure**, not lost Shopify text. The old select-then-buy path used the same card expansion and could share this limitation. The new failure transition explicitly claims to show the error and the requested mobile visibility check does not pass.

**Suggested fix:** after closing and expanding the plan, bring the error into view once layout has settled, accounting for sticky UI; preserve meaningful focus on the selected plan or error context. Alternatively show the existing error in the dialog and keep it actionable there. Avoid adding a second simultaneous live announcement.

## Verified, no finding

### Purchase parity and replacement

Used fresh Orca Chromium candidate and Link tabs. Independently injected a fetch recorder/mock cart in page memory; did not run the lane's `year_direct_check.py` or rely on its output. All cart reads and writes were intercepted. The real `replaceChoice` implementation ran; a wrapper recorded its finish callback's URL and returned no navigation URL, then marked successful responses `kcNavigating` to preserve the real leaving-page busy state. Thus the queue, clear/add/sync calls and payloads were exercised without navigating or touching a real cart.

The panel's `/cart/add.js` body was byte-equivalent after JSON serialization to the actual buybox CTA's body with Year selected:

| Field | Both paths |
| --- | --- |
| Main variant | `58451672170877` |
| Selling plan / quantity | `712155431293` / **3**, from `quantityFor` |
| Kit variants, in order | `58801117200765`, `58801116840317`, `42732469092534` |
| Each kit line | Quantity 1, `_welcome_kit: "true"`, `parent_id: 58451672170877` |
| Add attribute | `Subscription Name: Year Supply` |
| Layout sync | `Buybox layout: card` |
| Hotjar recorder | `kc_checkout`, `kc_checkout_year`, `kc_layout_card` |
| Checkout URL | `/checkout?discount=Welcome%20Kit` |

The mock cart containing the earlier Year and kit had all four old keys cleared by the real `replaceChoice` before the buybox retry added its one replacement set. Both paths use that same queue. Source inspection confirms rejected additions pass through `recoverChoice`; the empty-cart rejection probe restored the prior empty subscription attribute. Restoration of a nonempty rejected choice was source-reviewed, not independently simulated here.

`buy()` uses the same buybox variant and fixed plan ID. `snippets/kc-plan-config.liquid:57`–70 makes `kitLines` empty for customers already tagged `FREE WELCOME KIT RECEIVED`, matching the buybox snippet's eligibility gate. The missing explicit customer flag in the `buy()` call does not grant those customers another kit. Locale-specific checkout roots remain the shared `Shopify.routes.root` implementation.

### Unchanged buybox, busy presentation and double clicks

- Held the add response pending: Try once remained checked, the form's plan stayed empty, the actual Year card remained hidden, and the modal stayed open/locked. Successful completion up to intercepted navigation also left the buybox unchanged.
- Two immediate native DOM `.click()` calls on the dialog CTA produced one add and one set of checkout events: `karmiAddToCart` disables it synchronously before awaiting requests.
- The cloned spinner is a direct button child and receives the existing Dawn loading styles. Computed geometry confirmed a centered 18 px spinner container within a 48 px button, an animated SVG (`rotator`) and visible `rgb(255, 251, 246)` circle stroke; the label becomes transparent while loading. At 390 × 844 the panel CTA is x=20/y=776, 350 × 48; popup CTA x=38/y=741, 314 × 48. No clipping or missing-spinner defect was established. These are computed-rendering checks, not screenshot or real-device visual sign-off.
- On intercepted rejection the original Shopify description survives, disabled/loading are removed and the spinner becomes hidden. Panel/popup dismissal releases the lock and leaves focus on the selected Year radio. The mobile message-position problem is reported above.

### Popup and rollback

Popup mode, selected through a temporary extras-JSON change, ran the same Year payload and events while preserving Try once behind it. Its normal close control returns focus to the Year opener; failure closes it and selects Year. The shared lifecycle findings apply to both modes.

The `/off/` page reports `data-kc-once-layout="link"`, zero Year-link buttons and zero plan dialogs. `kcPlanExtras` returns no linked plans and `linkOpens: "card"`. The new handler cannot be reached through Link layout's UI. The independent tooltip rollback contract from earlier rounds is unchanged.

## Validation and boundaries

- Served `loop-widget.js`, `kc-plan-select.js` and `karmi-add-to-cart.js` matched worktree bytes by SHA-256; the changed widget hash is `86f527cb269a92fe67b546ceb8da45cf76ec5395c89eea3d00b7caa00898a7b8`.
- `node --check assets/loop-widget.js`: passed. `git diff --check 9de5fd9..ece4673` over the requested theme directories: passed.
- `shopify theme check --fail-level error`: **exit 0**, 261 files inspected, 19 warnings, no errors. Baseline unchanged.
- Local preview is captured HTML with local assets/emulated Liquid, not a fresh authenticated Shopify render. Customer eligibility and locale URL behavior were checked in source; no real cart, checkout, admin, theme-editor write, iOS/VoiceOver test, or live Hotjar delivery was attempted. In-memory configuration/DOM changes are test fixtures only.
- No theme files, staging, commits, stash, branch changes or pushes. This report is the only file written by the review; HEAD remains `ece4673`.
