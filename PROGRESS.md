# Estado de desarrollo
- Estado: Fases 00–08 completadas y verificadas. Frontend oficial publicado desde `main`. Reference Studio se desarrolla en `feature/reference-guided-studio`.
- Última fase trabajada: `10E.3`, generación guiada local.
- Último resultado verificado: 151 pruebas Python y 40 huellas de productos históricos coincidentes en Windows.
- Infraestructura: Next.js en Vercel, FastAPI en Render y Creative Studio en Streamlit Cloud. Opcionales 6, 8 y 10. El catálogo contiene 400 obras CC0 (240 compatibles estrictas y 160 requieren modo flexible).
- Evaluación complementaria pendiente: Lighthouse y revisión con lector de pantalla. Mantenimiento futuro: advertencia de deprecación de ESLint.
- El propietario aprobó las láminas comparativas de `10E.2`. Próximo prompt: `10E.4` cuando se autorice. La fase 09 queda pendiente hasta completar la validación de 10E.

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
- `10D.5` (2026-12-01): completada funcionalmente. El propietario confirmó la página pública, el primer despliegue en 35 segundos y el segundo con `NEXT_PUBLIC_SITE_URL`. Las consultas HTTPS con `curl.exe` verificaron las tres rutas y el origen de producción.
- `10E.0` (2026-12-01): base limpia `b2b9b84` en `main` y rama independiente creada. Regresión inicial: 73 pruebas Python y 9 de frontend.
- `10E.1` (2026-12-01): análisis en memoria de PNG, JPEG y WebP, cinco colores y 38 features compartidas, descriptores heurísticos y límites de decodificación. La regresión posterior pasó 103 pruebas Python y 9 de frontend. La evaluación bajo carga en Linux queda pendiente de la integración. Véanse `docs/REFERENCE_STUDIO_PLAN.md` y `docs/REFERENCE_STUDIO_VALIDATION.md`.
- `10E.2` (2026-12-01): SYNAPSE (CMA 149112) y ELYSIUM (CMA 106088), con conjuntos completos y dos láminas Strict de cinco temas sobre CMA 141168. Evidencia en `outputs/reference_studio/10E.2/`. Regresión de 110 pruebas, incluida la compatibilidad del enum OpenAPI. Publicación y flujo guiado reservados a fases posteriores.
- `10E.3` (2026-12-01): contexto de catálogo o referencia, AUTO heurístico, tres niveles, influencia, contenido y semillas en cinco temas. Genera siete PNG y el kit ZIP con manifiesto. Evidencias y medidas locales en `outputs/reference_studio/10E.3/`. Regresión de 151 pruebas. La integración y la medición de concurrencia en Linux quedan pendientes.

## Pendientes de la fase 09

- Ejecutar pytest final y pruebas funcionales de API y Streamlit. Cotejar IDs y CC0, 38 features, resultados de seis modelos y CV, salidas de notebooks, PNG y contraste. Validar el README desde una copia limpia con rehidratación de caché.
- Verificar o completar S01–S12 y SO1–SO3, con capturas reales y legibles. Revisar la tabla de modelos y gráficos para S10–S11.
- Preparar el informe de 1–2 páginas con las 11 respuestas, métricas verificadas, casos de error, justificación artística, declaración de IA y originalidad y bitácora real del estudiante.
- Preparar y verificar el ZIP con extracción limpia, inventario y exclusiones. Usar `apellido_nombre_PaletteForge.zip` cuando la entrega esté completa.
