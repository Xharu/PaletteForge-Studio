# Palette Forge Studio — Official Website (`web/`)

Infraestructura y landing page oficial de **Palette Forge Studio**, construida como proyecto autónomo Next.js (App Router, TypeScript estricto, Tailwind CSS) listo para desplegarse en Vercel con **Root Directory = `web`**.

## Fase 10D.1 — Frontend Foundation (Completada)
- Next.js `16.4.6`, React `19.3.0`, TypeScript `^5` (`strict: true`), Tailwind CSS `4.3.3`, ESLint `^9`.
- Tokens visuales (`#101214`, `#191C20`, `#353B43`, `#E5B77C`, `#F1EEE8`) y tipografías locales OFL (`Cormorant Garamond`, `Space Grotesk`, `IBM Plex Mono`, `Inter`).

## Fase 10D.2 — Cinematic Landing Page (Implementada)
- **HeroSection:** Composición editorial asimétrica con CMA `112626` (*The Supper at Emmaus*), franja cromática proporcional y CTAs (`Launch Studio`, `Explorar colección`).
- **MetricsStrip:** Métricas reales (`400` obras CC0, `5` colores/paleta, `3` direcciones, `2` modos).
- **ArtToExperienceSection:** Proceso visual de 4 etapas sobre CMA `141168`.
- **CreativeCollectionsSection:** Tres capítulos diferenciados (`NOCTURNE`, `ATLAS`, `ORBIT`) con paleta propia, pintura original, Title Screen y HUD reales.
- **PrintCollectionSection:** Exposición de los 3 posters editoriales A4 (`2480×3508`, `300 DPI`) respetando proporciones originales.
- **TechnologySection & CreativeAccessibilitySection:** Arquitectura FastAPI/K-means/WCAG/Pillow y comparativa `Strict` vs `Flexible`.
- **FinalCtaSection:** Cierre editorial con enlaces a Studio, Swagger Docs y GitHub.

## Scripts

```powershell
cd web
npm.cmd test
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run build
```

La suite `npm.cmd test` usa Node.js 22.18 o posterior para importar TypeScript sin compilación previa. Ejecutarla desde `web/` dentro del repositorio completo permite cotejar las tres paletas con `data/palettes.json`. El build estático utiliza exclusivamente los datos curados incluidos en `web/`.

```powershell
npm.cmd run dev
```

Si Turbopack falla por restricciones del sandbox Windows, ejecutar `npx.cmd next build --webpack` desde `web/`.

## Fase 10D.3 — Interactive Showcase

- **Chromatic Lab.** Selección de NOCTURNE, ATLAS y ORBIT, pinturas CC0 con créditos y tira cromática proporcional. El inspector muestra los cinco HEX, tripletas RGB, porcentajes con la precisión de la fuente y roles `dark`, `light` y `accent`. Permite copiar un HEX, la lista completa o variables CSS. Si falla el acceso al portapapeles, el texto queda disponible para copia manual.
- **Exportaciones cromáticas.** El JSON incluye atribución, tripletas RGB, proporciones `share` (0–1) y roles. El bloque CSS `:root` incluye `--palette-1` a `--palette-5`, sus proporciones en porcentaje y los roles.
- **Contrast Playground.** Simulación local con luminancia relativa sRGB y razón WCAG. Strict Mode usa los cinco colores de la obra. Flexible Mode habilita blanco y negro auxiliares solo para texto. Los umbrales AA (4.5:1) y AAA (7:1) de texto normal se evalúan antes del redondeo visual.
- **Game Experience Viewer.** Cinco tipos de PNG Strict por colección, con dimensiones y formato RGB/RGBA. Los enlaces descargan los PNG originales y el kit ZIP correspondiente. La vista de pantallas y assets usa directamente sus PNG. Las pinturas y los posters se visualizan con `next/image`; las descargas de posters apuntan al PNG A4 original de 300 DPI.
- **Ampliación.** Pinturas, pantallas, assets y posters abren en un diálogo nativo con Escape y retorno del foco.

Se añadieron 9 PNG y 3 ZIP desde `outputs/opcionales/kits/` (250 894 bytes). Los 6 PNG de pantallas y los 3 posters A4 se reutilizan desde `public/images/`. Se verificó que los archivos coinciden byte a byte con sus originales.

Validación en Windows con Node.js 26.14.0. `npm.cmd test` pasó 7 de 7 pruebas, con un aviso de Node por la detección del formato de módulo de los archivos TypeScript. Lint, TypeScript y el build con Turbopack pasaron. La ruta `/` se prerenderizó como estática. Chrome sin interfaz permitió comprobar el ancho de documento y controles a 390, 768, 1024 y 1440 px, la selección de colección y modos, el PNG RGBA de inventario servido y el cierre por Escape con restauración del foco. Queda pendiente la revisión visual manual y la comprobación del portapapeles en navegador.
