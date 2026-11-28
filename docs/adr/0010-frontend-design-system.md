# 0010. Frontend design system: Felix identity, motion, EN/ES

- Status: proposed
- Date: 2026-11-28

## Context
The take-home is for Felix. The owner wants the UI to carry Felix's visual identity and the smooth, staggered motion of a reference recording, in English and Spanish, on mobile and desktop.

## Decision
- Design tokens as CSS variables in Tailwind 4 `@theme`, copied from felixpago.com's production CSS (slate `#082422`, cyan `#2BF2F1`, lime `#DCFF00`, linen `#FEFCF9`, stone, concrete, data colors; radii 8/16/32; easing `cubic-bezier(.16,1,.3,1)`). Light theme.
- Fonts Plain (display) and Saans (text) loaded via `@font-face` from Felix's CDN; not committed.
- Motion with the `motion` library (route blur cross-fade, stagger, layout animations) plus CSS transitions; every animation off under `prefers-reduced-motion`.
- i18n with a typed dictionary per locale (`en`, `es`) and a client-side toggle stored in a cookie, so server components render the right language. No i18n framework.

## Alternatives rejected
- Free look-alike fonts: owner chose Felix's originals.
- Dark theme (closer to the recording): owner chose Felix's light theme.
- next-intl / route-based locales (`/es/...`): heavier than two dictionaries for ~150 strings.
- Hand-written CSS keyframes only: stagger and layout transitions get verbose and brittle.

## Consequences
- The UI looks like a Felix product; fonts depend on Felix's CDN being reachable (system sans fallback otherwise).
- One new frontend dependency (`motion`).
- Every new string needs both translations; a type check enforces that both dictionaries have the same keys.
