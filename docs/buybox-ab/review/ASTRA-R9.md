# ASTRA R9 — R8 close/reopen fix

Reviewed 28 November 2026 on `karmicare/buybox-ab`, HEAD `096cfd669c66289252f71ac96efd569735bff084`. Read AGENTS.md, ASTRA-R8.md and NOTES.md result 36; README.md remains absent.

**Verdict: ready — 0 P0, 0 P1, 0 P2, 0 nits.** R8's P2 is resolved; no new finding.

## R8 reproduction

Repeated `dialog.close(); document.querySelector('.kc-plan-link__btn').click()` in one browser evaluation on the EN candidate at port 9377. Waited for the actual queued `close` event and settled rendering; no synthetic `close` event or suppression listener. Popup mode was configured in browser memory only.

In all four mode/viewport combinations, the old observer disconnected once during replacement, the new observer remained connected after the stale event, the root lock remained set (`overflow: hidden`), and focus stayed on the new dialog's close button. The stale listener made no opener-focus call. Expanding mobile rewards triggered another observer callback and updated the allowance.

| Mode | Viewport | Receipt | Footer | Body bottom padding | Final-content clearance at maximum scroll |
| --- | --- | --- | --- | --- | --- |
| Panel | 1440 × 900 | All rows | 221 px | 245 px | 23.94 px |
| Popup | 1440 × 900 | All rows | 221 px | 245 px | 24 px |
| Panel | 390 × 844 | Collapsed / expanded | 142 / 215 px | 162 / 235 px | 19.61 px |
| Popup | 390 × 844 | Collapsed / expanded | 142 / 215 px | 162 / 235 px | 20 px |

## Close-path regression checks

Checked each path in **panel and popup at both widths**:

- Close button, native Orca Escape, and native pointer click on the outside area: dialog closed, observer disconnected exactly once and property cleared, root lock removed, overflow restored to `visible`, and focus returned to the Year link. Pointer-event targets confirmed the outside click reached the dialog itself.
- `pageshow` with `persisted: true`: same cleanup and link-focus results. `persisted: false` left the open dialog alone. These were dispatched PageTransitionEvents, not a real checkout/bfcache navigation.
- Purchase failure: replaced `KCPlanSelect.buy` in browser memory with a resolved stub exposing the existing error wrapper, then clicked the real dialog CTA. Each case called the stub once, closed, disconnected once, cleared the observer and freed the page. The real fallback selected Year and removed the link; focus correctly remained on the checked Year radio rather than the disconnected opener. No cart request was made.

## Scope and validation

- `git diff ce97e14..HEAD` changes only **assets/loop-widget.js** among theme files: two comment lines and `if (dialog.open) return;` at line 3163, before all close cleanup. Other changes are NOTES.md and ASTRA-R8.md. Existing disconnect-before-replacement and ordinary-close cleanup remain intact.
- The served JavaScript matched the worktree SHA-256: `befbe5314ddca508c5106beb090d1cba42646b40a34d900188587a2296979c27`.
- `node --check assets/loop-widget.js` and `git diff --check ce97e14..HEAD` passed. Theme Check was not rerun for this read-only, three-line review; result 36 records exit 0.
- Local captured/emulated preview in Orca Chromium only; no fresh Shopify render, Safari/device sign-off, real cart, checkout or admin operation. Observer/focus instrumentation and failure fixtures lived only in browser memory.
- Only this report was written; no theme edits, staging, commits, stash, branch changes or pushes. No fixes remain from this review.
