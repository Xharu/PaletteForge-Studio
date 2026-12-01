# Estado de desarrollo
- Estado: Fases 00–08 completadas y verificadas (`65 passed` previo a despliegue Cloud). Frontend web en `feature/vercel-website` con Quality & Accessibility verificada localmente.
- Última fase trabajada: `10D.4_quality_accessibility`.
- Último resultado verificado en sesión: pruebas web 9/9, lint, TypeScript, build estático con Turbopack y comprobaciones en Chrome.
- Decisiones iniciales: arquitectura modular local + despliegue Cloud (`Render` + `Streamlit Cloud`); opcionales 6, 8 y 10; 400 obras CC0 (240 compatibles estrictas / 160 requieren modo flexible).
- Pendientes: configurar el origen definitivo, ejecutar Lighthouse y revisar con lector de pantalla. Próximo prompt: `10D.5`, cuando se solicite.

## Registro de fases
- `00_bootstrap`–`07_studio`: completadas (`57 passed, 1 warning in 13.30s`).
- `08_print` (2026-12-01): completada (`65 passed` previo a Cloud).
- `10C.1_creative_accessibility` (2026-12-01): completada.
  - Validación acotada previa: `tests/test_creative_accessibility.py` + `tests/test_studio.py` + `tests/test_print.py` → `24 passed in 10.02s`; `py_compile` correcto.
- `10D.1_vercel_website_foundation` (2026-12-01): completada (`lint`, `typecheck`, `next build --webpack` OK).
- `10D.2_cinematic_landing` (2026-12-01, rama `feature/vercel-website`):
  - Secciones en `web/src/components/sections/`: `HeroSection`, `MetricsStrip`, `ArtToExperienceSection`, `CreativeCollectionsSection`, `PrintCollectionSection`, `TechnologySection`, `CreativeAccessibilitySection`, `FinalCtaSection`.
  - Recursos añadidos en `web/public/images/`: posters A4 300 DPI (`print-112626-nocturne.png`, `print-141168-atlas.png`, `print-135420-orbit.png`).
  - Validación en sesión: `npm.cmd run lint` -> exit 0; `npm.cmd run typecheck` -> exit 0; `npx.cmd next build --webpack` -> exit 0 (`Route /: Static`). Pendiente inspección visual local en `localhost:3000`.
- `10D.3_interactive_showcase` (rama `feature/vercel-website`):
  - Chromatic Lab, Contrast Playground, Game Experience Viewer y diálogo reutilizable. Descargas locales de PNG y ZIP originales, exportación cromática JSON y copia de variables CSS. Se mantuvieron las ocho secciones previas y la composición del Hero.
  - Recursos incorporados: 9 PNG de kits y 3 ZIP (250 894 bytes), verificados contra los originales. Los Title Screens, HUDs y posters ya existían en `web/public/images/`.
  - Desde `web/`: `npm.cmd test` → 7/7; `npm.cmd run lint` y `npm.cmd run typecheck` → exit 0; `npm.cmd run build` → exit 0 (Turbopack, ruta `/` estática).
  - Chrome sin interfaz: sin desbordamiento horizontal en las comprobaciones a 390, 768, 1024 y 1440 px. Selectores cromáticos y de modo, descarga servida como PNG RGBA y foco del diálogo verificados.
- `10D.4_quality_accessibility` (2026-12-01, rama `feature/vercel-website`):
  - Favicon PF, tarjeta Open Graph 1200 × 630 con NOCTURNE, metadatos en español, URL canónica configurable, robots y sitemap. WOFF2 local y prioridad del Hero. Datos y exportaciones conservan precisión y los PNG y ZIP originales se mantienen byte a byte.
  - Chrome verificó reflujo a 1920, 1440, 1024, 768, 390 y 320 px, texto al 200 %, teclado, foco, portapapeles, cuatro descargas y cinco diálogos. axe-core 4.14.1 sin infracciones en tres estados comprobados. Chrome local observó LCP de 116–368 ms a 1440 px y 148–176 ms a 390 px, con CLS máximo de 0,00633.
  - Desde `web/`: `npm.cmd test` → 9/9, `npm.cmd run lint`, `npm.cmd run typecheck` y `npm.cmd run build` → exit 0. Configuración Vercel documentada en `web/README.md`.
