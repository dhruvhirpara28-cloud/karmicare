# ASTRA R8 — Year panel receipt and shared receipt refactor

Reviewed 28 November 2026 on `karmicare/buybox-ab`, HEAD `ce97e149cfbe2400c4e03dd59be6e8c71555bb55`. Scope: `git diff e9d3139..ce97e14 -- assets/loop-widget.js assets/kc-buybox.css`, its receipt callers, and NOTES.md result 35. Read AGENTS.md and prior review context R1–R7; README.md is absent in this checkout.

**Verdict: ready with fixes — 0 P0, 0 P1, 1 P2, 0 nits.** The buybox refactor preserves receipt output in the tested cases. Fix the reopened-dialog observer cleanup race below.

## Finding

### P2 — A delayed close event disconnects the reopened dialog's footer observer

**Location:** `assets/loop-widget.js:3163` (cleanup in the `close` listener), with replacement observer installed at `assets/loop-widget.js:3325`.

The dialog element is reused. `dialog.close()` queues its `close` event; opening the dialog again before that event runs installs a new `kcFooterObserver` on the same element. The old event's listener then disconnects and nulls **the new observer**, removes the new opening's page lock, and attempts to restore opener focus. There is no `if (dialog.open) return` guard. The info-sheet's analogous listener already has that guard at `assets/kc-info-sheet.js:70`.

**Failure scenario:** close and quickly reopen Year before the queued close event is delivered. After the old event runs, the new receipt's footer can never update the body's bottom allowance. This appeared during sequential preview operations and was isolated deterministically by calling `dialog.close(); document.querySelector('.kc-plan-link__btn').click()` in one browser evaluation, then letting the browser process/render normally. No synthetic `close` event was dispatched. This is a lifecycle-order reproduction, not a claim that every ordinary close/reopen fails or a measured physical double-click timing threshold.

At **1440 × 900**, after animations and event delivery settled:

| Mode | Dialog open | Observer | Footer height | Body bottom padding | Footer top | Last body content bottom at maximum scroll |
| --- | --- | --- | --- | --- | --- | --- |
| Panel, race | yes | null | 221 px | 112 px | 679 px | 788.06 px |
| Popup, race | yes | null | 221 px | 112 px | 599 px | 708 px |

Thus approximately **109 px of the final content remains under the footer**, even after scrolling to the end. The root scroll-lock class is also gone. The latter cleanup weakness predates this diff; disconnecting the replacement observer and losing receipt-sized padding is the new consequence introduced here.

**Suggested fix:** ignore the queued close event when `dialog.open` is already true, before doing any observer, scroll-lock or focus cleanup. Alternatively tie cleanup to an opening generation and its own observer. Preserve normal close cleanup and the existing disconnect-before-replacement behavior.

**Fix-direction check, browser memory only:** a capture listener that suppresses stale close handling when the dialog is open left the reopened popup's observer active and page locked. Its 221 px footer received 245 px body padding, with the final content 24 px above the footer. Resizing to 390 px and expanding rewards produced a 215 px footer, 235 px padding and a 20 px clearance. An ordinary final close still disconnected the observer. No source fix was made.

## Verified, no finding

### Shared buybox receipt refactor

Loaded the actual pre-change `updateKcPricingSummary` and `checkPlanQualifiesForWelcomeKit` from `e9d3139` into the local browser under separate names. Ran old and new functions against the same rendered DOM and state, restoring the receipt markup before each invocation, and compared the **entire receipt outerHTML**. The old function used the old eligibility function. These are function-equivalence tests with controlled page-memory state, complemented by real plan selection below.

- **264 comparisons:** EN/NL/FR × candidate/Link rollback × 44 cases. Each set covered all nine captured allocation IDs, one-time at requested quantities 1 and 3, and four kit lists: blank, Year only, unrelated ID, and mixed invalid/valid IDs. No mismatches. On Link, there is no new quantity field and its existing one-time quantity remains 1; the candidate verifies €67/€201 for quantities 1/3.
- All nine allocation IDs were exercised, including seven hidden legacy IDs, by controlled Loop state. The captured public UI disables/hides those legacy options; this does not claim they are ordinarily selectable. Existing unknown-type plans retain their existing blank interval labels.
- **30 additional comparisons:** billing-policy units day/week/month/year/unknown/empty with counts 0/1/2/8/string-3; no mismatches. The buybox's existing billing-policy precedence, count coercion and translation fallback remain intact.
- **44 additional comparisons:** featured-product receipt shape in page memory, with its product-keyed ID, existing homepage Care Credit label, and no Welcome Kit row; no mismatches. Source review of `sections/featured-product.liquid:213` and `templates/index.json:742` confirms those caller differences and the shared translation attributes. This was not a fresh homepage Liquid render.
- The per-brushing amount calculation removed from the subscription branch had no displayed consumer; its billed-label behavior is preserved. The remaining brushings-positive gate is retained behavior, not a newly introduced output change. No new dead helper or actionable stale-comment regression found.

### Panel receipt parity and data changes

For **EN, NL and FR**, captured the Year receipt without choosing Year, then selected Year using the real `KCPlanSelect.choose`. Total, billing text, interval, reward row text/values/visibility and tooltip text matched. Direct receipt construction left the selected plan/group and original receipt HTML unchanged. Opening the actual Year link likewise retained Try once behind the modal.

| Plan | EN total | Billing / interval | Rewards |
| --- | --- | --- | --- |
| Try once, 1 / 3 | €67 / €201 | One-time; €0.56 per brushing note | Hidden |
| 60-Day, real selection | €59 | Billed every 60 days / 60 days | €5.90 Care Credit; kit; no Check-up Reward |
| Year, panel and real selection | €354 | Billed yearly / year | €70.80 Care Credit; €40 Check-up Reward; kit value €21, FREE |

NL and FR retained their localized money formats and receipt/tooltip wording, including `Jaarlijks gefactureerd` / `/ jaar` and `Facturé chaque année` / `/ an`.

- The captured product has one variant. A temporary second variant with Year allocation price 10000, made selected through Loop state, yielded **€300 total and €60 Care Credit**, confirming allocation lookup follows the selected variant. This is a synthetic variant fixture, not a live merchant variant change.
- Changing the kit plan list between constructions correctly showed/hid the kit row; blank and invalid-plus-valid handling matches the buybox helper. The panel's kit tiles now use that same eligibility helper. Configuration changes here were in browser memory only.
- Zero allocation price and absence of the source receipt both returned `null`; source inspection also confirms missing variant/plan/allocation guards. The cloned receipt strips original IDs, and its disclosure receives new matching label/reward IDs.
- The receipt is a snapshot rebuilt on each opening. No new live subscription to changes while the modal is open is introduced; the underlying variant controls are inert while the modal is open. Theme-editor/live asynchronous changes inside an already-open modal were not represented as tested behavior.
- All three `/off/` pages had zero Year-link buttons; their receipt outputs matched the pre-change function. The new dialog receipt is not activated by Link rollback.

### Chevron, tooltips and geometry

- At 390 px the native button was named **Total today** through `aria-labelledby`, controlled the actual rewards element, and switched `aria-expanded` false/true. Native Orca **Enter and Space** keypresses expanded and collapsed it. Hidden reward rows disappeared from the accessibility snapshot; expanded rows and their two named information buttons appeared.
- At 750 px the toggle computed to `display:none` and rewards showed; at 749 px it computed to `display:flex` and closed rewards hid. Desktop starts with all rows visible regardless of the phone disclosure class. No duplicate visible source-label IDs were introduced.
- With actual reduced-motion emulation enabled, the chevron's computed transition duration was **0s** and the panel had no opening animation. The mobile focus-visible rule uses the intended focus token, stroke and offset. **Limit:** Orca's background page did not activate `:focus-visible` after its focus/keypress sequence, so this checks the rule and functioning keyboard control, not a painted focus ring or screen-reader/device sign-off.
- Both footer information buttons opened the correct named mobile sheet. Escape closed each sheet, returned focus to its information button, and left the Year panel open. The cloned popover text supplies the sheet content unchanged.
- Desktop native hover made the footer popovers visible. EN and FR bounds fit inside the panel, and the EN popup's Care Credit popover fit inside its inner frame; NL's checked Check-up popover also fit. No confirmed clipping defect. The mobile sheet interceptors remain independent of the footer disclosure.

Normal, settled openings provide the intended footer allowance:

| Mode / viewport | Receipt | Footer height | Body bottom padding | Clearance at maximum body scroll |
| --- | --- | --- | --- | --- |
| Panel, 390 × 844 | Closed | 142 px | 162 px | ~20 px |
| Panel, 390 × 844 | Open | 215 px | 235 px | ~20 px |
| Panel, 1440 × 900 | All rows | 221 px | 245 px | ~24 px |
| Popup, 390 × 844 | Closed | 142 px | 162 px | 20 px |
| Popup, 390 × 844 | Open | 215 px | 235 px | 20 px |

Instrumented ordinary close/reopen cycles disconnected each previous observer once and cleared the dialog property after close, including popup Close and Escape. No accumulating observer leak was observed. The P2 concerns **premature cleanup of a replacement observer**, not accumulation. Initial immediate measurements can precede ResizeObserver delivery or catch an animation; only settled measurements substantiate the overlap finding.

## Validation and limits

- `node --check assets/loop-widget.js`: passed. `git diff --check e9d3139..ce97e14`: passed.
- `shopify theme check --fail-level error`: **exit 0**, 262 files, **19 warnings, no errors**. Baseline unchanged.
- Served assets matched worktree bytes by SHA-256: `loop-widget.js` = `b4d10e886696074e121edc440ee20a80e05e326d804485e25463f05680963b98`; `kc-buybox.css` = `66a80151345691bd5bcbcc945140915b7e03fef432be8759d7c81a7fc68260bd`.
- Used independent Orca Chromium probes, not the lane's receipt test as a pass/fail oracle. The local preview contains captured HTML and emulated Liquid. No fresh Shopify/homepage render, screenshot artifact, iOS Safari, VoiceOver, real theme setting change, cart mutation, checkout, or admin write was performed. Existing preview analytics CORS errors were unrelated to these checks.
- Only this report was written. No theme edits, staging, commits, stash, branch changes or pushes. HEAD remained `ce97e14`.
