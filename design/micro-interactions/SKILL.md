---
name: micro-interactions
description: Design-agnostic defaults for UI micro-decisions — control placement and visibility, feedback timing, loading and error states, validation timing, disabled actions, undo vs. confirm, optimistic vs. pessimistic updates, motion, and accessibility across states. Use when building, reviewing or polishing any interactive control, form, button, toast, loading state or transition, whatever the framework or visual style.
---

# Micro-Interactions

Small UI choices (shape, density, spacing, state transitions, where a control sits) never act alone.
Adding or resizing one control shifts hierarchy, hit areas and balance everywhere else. Treat the
rules below as defaults and decision axes, not a checklist to apply blindly.

**Scope:** behavior and feedback of individual controls. Visual style (colors, borders, type) belongs
to the project's own style guide. For resolving genuinely ambiguous input (click vs. double-click,
tap vs. hold, click vs. drag), the manual `/interaction-intent` skill goes deeper.

## Core principles

1. **Protect the primary flow.** Default to the cleanest layout that serves the core task. Push
   secondary tools, upsells and edge-case controls into progressive disclosure.
2. **Put feedback where attention already is.** Loading, progress, validation and errors appear next
   to the control that triggered them or the content they affect. Never hijack an unrelated input,
   and never leave the user unsure whether the action registered.
   ([NN/g](https://www.nngroup.com/articles/microinteractions/))
3. **Match feedback to latency thresholds.**
   | Wait | Response |
   |---|---|
   | ≤ ~0.1 s | Acknowledge directly (pressed state, instant update). No spinner. |
   | > ~1 s | Show a working / pending indicator. |
   | > ~10 s | Determinate progress plus a cancel path. |

   ([Nielsen](https://www.nngroup.com/articles/response-times-3-important-limits/))
4. **Gate motion by frequency; keep it interruptible.** High-frequency actions (shortcuts, command
   palettes, rapid navigation) get little or no animation. Occasional transitions stay brisk,
   originate from their trigger, and can be interrupted mid-flight.
   ([Rauno Freiberg](https://every.to/p/invisible-details-of-interaction-design);
   [Emil Kowalski](https://skills.tenten.co/en/docs/skills-atlas-emilkowalski-skills))
5. **Prevent errors first; prefer undo over confirmation.** Use affordances and constraints to stop
   slips. Confirm only destructive, hard-to-reverse actions; give reversible ones an undo window so
   users don't learn to click through dialogs.
6. **Async and failure states are first-class.** Block double-submits while a request is pending.
   Pair every optimistic update with a visible rollback on failure. Don't auto-dismiss an error
   before it can be read.
   ([Error-preventing micro-interactions](https://medium.com/@atnoforuiuxdesigning/micro-interactions-that-prevent-errors-not-just-decorate-f691cbb32c83))
7. **Accessibility holds in every state.** Visible focus indicators; accessible names on icon-only
   controls; hit areas of at least 24×24 CSS px (extend the clickable region invisibly when the icon
   is smaller); a keyboard equivalent for every gesture; a `prefers-reduced-motion` fallback that
   still communicates the state change.
   ([Invisible Details](https://www.bouthouri.co/en/blog/invisible-details-of-interaction-design))

## Decision trade-offs

Pick per case. The right-hand column says when each side wins.

| Decision | Option A | Option B | Choose by |
|---|---|---|---|
| **Control visibility** | Related actions visible side by side | Morph / swap controls by state | *Discoverability vs. space.* Keep visible when recognition matters; morph on tight viewports or when actions are mutually exclusive. |
| **Secondary tools** | Inline in the primary bar | Overflow menu, popover or shortcut | *Speed vs. calm.* Expose frequent power-user actions; hide occasional ones. |
| **Container growth** | Expand freely with content | Cap and scroll, or collapse into chips | *Visibility vs. stability.* Let short content grow; cap before the control crowds out its context. |
| **Input modality** | Desktop-first (shortcuts, hover, `Enter` submits) | Touch-first (explicit triggers, no hover-only info) | Scope hover polish to fine pointers (`@media (hover: hover) and (pointer: fine)`); always give touch and keyboard fallbacks. |
| **Validation timing** | Live on every keystroke | Reward early, punish late: error on blur/submit, clear as soon as fixed ([Smashing](https://www.smashingmagazine.com/2016/09/how-to-design-error-states-for-mobile-apps/)) | Live checks for complex format rules (passwords); otherwise don't scold mid-entry. |
| **Unavailable actions** | Disabled until prerequisites are met | Focusable (`aria-disabled`) or enabled, and explain on attempt ([CSS-Tricks](https://css-tricks.com/making-disabled-buttons-more-inclusive/); [Smart Interface Design Patterns](https://smart-interface-design-patterns.com/articles/disabled-buttons/)) | A silent disabled button hides what is missing. If disabled, show what's needed nearby; or validate clearly on submit. |
| **Destructive guardrails** | Confirmation dialog | Act now, generous undo window | Confirm only irreversible or high-impact actions; undo for frequent reversible ones. |
| **Async feedback** | Optimistic (update now, roll back on error) | Pessimistic (pending state until confirmed) | Optimistic for high-success, reversible toggles; pessimistic for irreversible, financial or external-side-effect actions. |
| **Proactive assistance** | Dynamic hints, inline suggestions, inferred defaults | Static minimal prompts, neutral defaults | Subtle, ignorable hints for onboarding or repetitive work; stay neutral when predictions interrupt or feel invasive. |

## How to apply

**Building:** for each interactive element, decide the trade-offs that apply from the table, then
implement every state in the check below before calling it done.

**Reviewing:** walk each control through the check below and report gaps as
`control — missing/incorrect — fix`. Lead with failures that lose data or block the user
(double-submit, unreadable error, no keyboard path), then everything else.

## Final check

Before finishing any micro-interaction, verify:

- **Trigger & target:** hit area comfortable (≥ 24×24 px), keyboard-reachable, and clear about what it
  does.
- **State coverage:** idle, hover/focus, active/pending, empty and error all handled, with no
  jarring layout shift between them.
- **Reversibility:** the user can interrupt, cancel or undo after a slip.
- **Restraint:** every control, animation and hint earns its place given how often it's triggered.
