# Ticket 16: Felix design system, app shell, motion primitives, EN/ES

- Spec: docs/work/03-frontend-redesign/spec.md (R1, R2, R7)
- Blocked by: none
- Status: done

## Slice
Open the app on desktop or phone: Felix fonts, colors and wordmark; sidebar (desktop) or bottom nav (mobile); blur cross-fade between routes; EN/ES toggle that sticks. Existing pages render inside the new shell (restyle comes later).

## Acceptance criterion
```
cd frontend && npx tsc --noEmit && npm run lint && npm run build   -> green
rg '#[0-9a-fA-F]{6}' frontend/src --glob '!globals.css'            -> no matches
make up; CSS bundle served by localhost:3000 contains Plain-Extrabold and SaansRegular (fonts)
Browser: toggle ES -> nav labels in Spanish after reload; 390 px -> bottom nav, no horizontal scroll
```

## Out of scope
New pages, new endpoints.
