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
npm.cmd run dev
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run build
npx.cmd next build --webpack
```
