# Plan: Ticket 16, Felix design system, app shell, motion, EN/ES

- Spec: specs/frontend-redesign.md (R1, R2, R7)
- Ticket: tickets/frontend-redesign/16-design-shell.md
- Status: accepted (owner: "si y comenza ya", 2026-11-28)

## Files that change
- `frontend/src/app/globals.css`: Felix tokens in `@theme` (colors, radii, easing, shadow, fonts), `@font-face` Plain 700/900 + Saans 400/500/600 from Felix CDN; old token names (`ink`, `muted`, `line`, `surface`, `canvas`, `accent`, `pos`, `neg`, `neu`) re-pointed to Felix values so existing pages pick up the look before 17-20.
- `frontend/public/felix-logo.svg` (slate wordmark), `frontend/src/app/icon.png` (Felix favicon).
- `frontend/src/i18n/{en,es,index}.ts`: typed dictionaries (`es: typeof en`), `getLocale()` (cookie `lang`, server), `I18nProvider` + `useT()` (client).
- `frontend/src/components/motion.tsx`: `Stagger`, `StaggerItem`, `GrowBar`, `SwapNumber`, `Skeleton`; `MotionConfig reducedMotion="user"`.
- `frontend/src/app/template.tsx`: route enter = blur + fade + 6 px rise (0.35 s, Felix easing). App Router re-mounts templates per navigation; exit animations are not reliable there, so the cross-fade is enter-side only.
- `frontend/src/app/loading.tsx`: shape skeleton.
- `frontend/src/components/shell/{AppShell,Sidebar,TopBar,BottomNav,LangToggle,CompanyDrawer}.tsx`: desktop sidebar (wordmark, companies with ticker badge + count, menu, collapse with animated width remembered in localStorage), top bar (breadcrumb, language toggle, Ask pill), mobile bottom nav + companies drawer.
- `frontend/src/app/layout.tsx`: async; reads locale, fetches companies (empty list if API is down), renders the shell.
- `frontend/src/components/Timeline.tsx`: colors via CSS variables (no hex).
- `frontend/package.json`: `motion`.
- `frontend/Dockerfile`: copy `public/` into the runtime image (found during verification: the logo returned 404 because `public/` was empty before and never copied).
- `frontend/src/app/favicon.ico` removed (Next default) in favour of `icon.png`.
- `README.md`: note that Plain and Saans belong to Felix and load from Felix's CDN.
- Menu in this ticket: Overview, Ask, Status (Board and Reports are added by tickets 18 and 19 with their pages).

## Order of work
1. `npm i motion`; tokens + fonts + logo/favicon.
2. i18n module.
3. Motion primitives, template, loading.
4. Shell components + layout.
5. Timeline colors; README.
6. Gates: `npx tsc --noEmit`, `npm run lint`, `npm run build`, hex check; `make up`; screenshots 1440 / 390 px in EN and ES.

## Risks
- Server layout fetching companies: API down must not break the shell (try/catch -> []).
- Cookie read makes every page dynamic (already `force-dynamic`).
- Felix CDN unreachable: fallback sans stack.

## Proof
```
npx tsc --noEmit && npm run lint && npm run build   -> green
rg '#[0-9a-fA-F]{6}' src --glob '!globals.css'      -> nothing
curl -s localhost:3000 | grep -c website-files.com   -> >= 1
screenshots: 1440 + 390, EN + ES
```
