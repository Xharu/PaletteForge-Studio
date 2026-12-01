# Estado de desarrollo
- Estado: Fases 00–08 completadas y verificadas (`65 passed` previo a despliegue Cloud). Fase `10C.1` (**Creative Accessibility & UX**) implementada en rama `feature/creative-accessibility`, pendiente de validación local completa (`TestClient` y revisión visual en Studio).
- Fase activa: `10C.1_creative_accessibility` (implementada, pendiente validación local).
- Último resultado verificado en sesión: `tests/test_creative_accessibility.py` + `tests/test_studio.py` + `tests/test_print.py` -> `24 passed in 10.02s`; `py_compile` OK.
- Decisiones iniciales: arquitectura modular local + despliegue Cloud (`Render` + `Streamlit Cloud`); opcionales 6, 8 y 10; 400 obras CC0 (240 compatibles estrictas / 160 requieren modo flexible).
- Bloqueos: ninguno técnico. Pendiente ejecución local de suite completa con `TestClient` y revisión visual antes de merge/despliegue.

## Registro de fases
- `00_bootstrap`–`07_studio`: completadas (`57 passed, 1 warning in 13.30s`).
- `08_print` (2026-12-01): completada (`65 passed` previo a Cloud).
- `10C.1_creative_accessibility` (2026-12-01): completada.
- `10D.1_vercel_website_foundation` (2026-12-01): completada (`lint`, `typecheck`, `next build --webpack` OK).
- `10D.2_cinematic_landing` (2026-12-01, rama `feature/vercel-website`):
  - Secciones en `web/src/components/sections/`: `HeroSection`, `MetricsStrip`, `ArtToExperienceSection`, `CreativeCollectionsSection`, `PrintCollectionSection`, `TechnologySection`, `CreativeAccessibilitySection`, `FinalCtaSection`.
  - Recursos añadidos en `web/public/images/`: posters A4 300 DPI (`print-112626-nocturne.png`, `print-141168-atlas.png`, `print-135420-orbit.png`).
  - Validación en sesión: `npm.cmd run lint` -> exit 0; `npm.cmd run typecheck` -> exit 0; `npx.cmd next build --webpack` -> exit 0 (`Route /: Static`). Pendiente inspección visual local en `localhost:3000`.
