# Palette Forge Studio — Official Website (`web/`)

Sitio oficial de **Palette Forge Studio**, publicado en Vercel como proyecto autónomo Next.js (App Router, TypeScript estricto y Tailwind CSS). [Frontend de producción](https://palette-forge-studio.vercel.app/).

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

- **Chromatic Lab.** Selección de NOCTURNE, ATLAS y ORBIT, pinturas CC0 con créditos y tira cromática proporcional. El inspector muestra los cinco HEX, tripletas RGB, porcentajes con hasta dos decimales y roles `dark`, `light` y `accent`. Permite copiar un HEX, la lista completa o variables CSS. Si falla el acceso al portapapeles, el texto queda disponible para copia manual.
- **Exportaciones cromáticas.** El JSON incluye atribución, tripletas RGB, proporciones `share` (0–1) y roles. El bloque CSS `:root` incluye `--palette-1` a `--palette-5`, sus proporciones en porcentaje y los roles.
- **Contrast Playground.** Simulación local con luminancia relativa sRGB y razón WCAG. Strict Mode usa los cinco colores de la obra. Flexible Mode habilita blanco y negro auxiliares solo para texto. Los umbrales AA (4.5:1) y AAA (7:1) de texto normal se evalúan antes del redondeo visual.
- **Game Experience Viewer.** Cinco tipos de PNG Strict por colección, con dimensiones y formato RGB/RGBA. Los enlaces descargan los PNG originales y el kit ZIP correspondiente. La vista de pantallas y assets usa directamente sus PNG. Las pinturas y los posters se visualizan con `next/image`; las descargas de posters apuntan al PNG A4 original de 300 DPI.
- **Ampliación.** Pinturas, pantallas, assets y posters abren en un diálogo nativo con Escape y retorno del foco.

Se añadieron 9 PNG y 3 ZIP desde `outputs/opcionales/kits/` (250 894 bytes). Los 6 PNG de pantallas y los 3 posters A4 se reutilizan desde `public/images/`. Se verificó que los archivos coinciden byte a byte con sus originales.

Validación de 10D.3 en Windows con Node.js 26.14.0. Pasaron las siete pruebas originales, lint, TypeScript y el build estático con Turbopack. Las verificaciones de navegador ampliadas de 10D.4 se registran a continuación.

## Fase 10D.4 — Quality & Accessibility

- Los porcentajes de la interfaz usan formato español con hasta dos decimales. JSON, CSS, cálculo WCAG y tiras proporcionales conservan la precisión de los datos curados.
- El Playground muestra AA y AAA con texto, umbrales y símbolos. Incluye una explicación accesible del botón de muestra. El menú móvil y los diálogos responden a Escape y devuelven el foco al control de apertura. Los destinos internos reciben el foco y el primer Tab revela el enlace para saltar al contenido.
- El favicon PF usa las convenciones `app/icon.svg` y `app/favicon.ico`. La imagen social local `public/palette-forge-social.jpg` mide 1200 × 630 px y usa la pintura CC0 *The Supper at Emmaus*, su tira de colores NOCTURNE y la tipografía del sitio.
- El Hero carga su pintura con prioridad alta y tamaños acordes a las columnas. Las imágenes de secciones inferiores se cargan de forma diferida y las ampliaciones se insertan al abrir el diálogo. Los PNG de pantallas estrictas se sirven directamente. Las descargas enlazan a los archivos originales.
- `next/font/local` sirve las mismas familias en WOFF2. Cormorant Garamond y Space Grotesk se precargan. Los archivos originales y las licencias OFL están en `public/fonts/`.

## Fase 10D.5 — Despliegue en Vercel

### Configuración aplicada

| Ajuste | Valor |
| --- | --- |
| Plan | Hobby |
| Proyecto | `palette-forge-studio` |
| Rama de producción | `main` |
| Framework | Next.js |
| Root Directory | `web` |
| Install Command | `npm ci` |
| Build Command | `npm run build` |
| Output Directory | Valor predeterminado de Next.js |

El lockfile contiene las dependencias y los binarios opcionales para Linux. El build funciona desde `web/` con Node y los recursos locales. La suite de tests se ejecuta desde el repositorio completo porque compara las paletas con el dataset fuente. [Versiones de Node.js admitidas por Vercel](https://vercel.com/docs/functions/runtimes/node-js/node-js-versions).

### Variables públicas

| Variable pública | Valor en producción |
| --- | --- |
| `NEXT_PUBLIC_SITE_URL` | `https://palette-forge-studio.vercel.app` |
| `NEXT_PUBLIC_STUDIO_URL` | `https://paletteforge-studio.streamlit.app/` |
| `NEXT_PUBLIC_API_URL` | `https://paletteforge-api.onrender.com` |
| `NEXT_PUBLIC_SWAGGER_URL` | `https://paletteforge-api.onrender.com/docs` |
| `NEXT_PUBLIC_GITHUB_URL` | `https://github.com/Xharu/PaletteForge-Studio` |

### Procedimiento

1. Importar el repositorio en Vercel y aplicar la configuración de la tabla. [Repositorio de Palette Forge Studio](https://github.com/Xharu/PaletteForge-Studio).
2. Guardar las variables de la tabla en el entorno **Production**.
3. Ejecutar el despliegue de producción en Vercel. Volver a desplegar tras cambiar una variable para incorporarla a la compilación.
4. Abrir la portada y verificar que robots apunta al sitemap oficial y que este contiene la URL canónica. [Portada](https://palette-forge-studio.vercel.app/) · [robots.txt](https://palette-forge-studio.vercel.app/robots.txt) · [sitemap.xml](https://palette-forge-studio.vercel.app/sitemap.xml).

Con `NEXT_PUBLIC_SITE_URL`, el build activa la indexación y emite URL canónica, Open Graph y tarjeta grande de X con URLs absolutas, `robots.txt` con referencia al sitemap y `sitemap.xml` con la portada. Con la variable ausente, la portada usa `noindex`, el sitemap queda vacío y se omiten las URLs absolutas y la referencia al sitemap. El favicon y la imagen social siguen disponibles localmente.

### Validación de producción

- El propietario confirmó que la página pública funciona. Informó un primer despliegue exitoso en 35 segundos y un segundo despliegue tras configurar `NEXT_PUBLIC_SITE_URL`.
- Una comprobación directa con `curl.exe` devolvió HTTP 200 en la portada, `robots.txt` y `sitemap.xml`. Robots contiene `User-Agent: *`, `Allow: /` y la referencia al sitemap oficial. El sitemap contiene `https://palette-forge-studio.vercel.app/`.
- Evaluación complementaria pendiente en producción con Lighthouse y lector de pantalla. Revisar la advertencia de deprecación de ESLint en una tarea de mantenimiento futura.

## Validación local

```powershell
cd web
npm.cmd test
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run build
npm.cmd run start -- --hostname 127.0.0.1 --port 3000
```

Para probar los metadatos absolutos en local, asigna un origen HTTPS de prueba a `$env:NEXT_PUBLIC_SITE_URL` antes de `npm.cmd run build`. Inspecciona el HTML de la portada, `/robots.txt`, `/sitemap.xml` y `/palette-forge-social.jpg` servidos por el build local.

## Resultados de 10D.4

- Windows, Node.js 26.14.0 y Next.js 16.4.6. `npm.cmd test` pasó 9/9, incluidas las siete pruebas existentes. `npm.cmd run lint`, `npm.cmd run typecheck` y `npm.cmd run build` salieron con código 0. Turbopack prerenderizó la portada, el icono, robots y sitemap. Node emitió el aviso de formato de módulo ya presente en 10D.3.
- Chrome 158 sin interfaz a 1920, 1440, 1024, 768, 390 y 320 px. Los anchos de documento coincidieron con el área disponible. Las cajas de las 17 imágenes preservaron proporciones y los controles comprobados tuvieron un mínimo de 28 px. El texto al 200 % con viewport de 640 px replegó el contenido y mantuvo los controles visibles. Se recorrieron 44 destinos con Tab en escritorio y 39 en móvil, todos con indicador de foco.
- Se comprobaron el salto a contenido, los cinco destinos internos, navegación móvil con Escape, selección de las tres colecciones, Strict y Flexible, actualización de resultados y los cinco diálogos. La prueba de portapapeles leyó las tres copias y comprobó el campo manual ante un fallo simulado. Por teclado se descargaron JSON, un PNG RGBA, un ZIP y un póster A4. Se cotejaron 21 archivos PNG y ZIP servidos con sus originales locales. Los tres A4 miden 2480 × 3508 px y sus metadatos equivalen a 300 DPI. Las cartas y atlas conservan píxeles transparentes y opacos.
- Launch Studio, Swagger Docs y GitHub devolvieron HTTP 200 al comprobar los destinos públicos. Los metadatos canónicos y sociales, robots y sitemap se comprobaron también con un origen HTTPS de prueba en un build local.
- axe-core 4.14.1 reportó cero infracciones en las reglas ejecutadas en escritorio, móvil y con diálogo abierto. El cálculo complementario dio al menos 9,08:1 para los textos del encabezado que axe dejó pendientes y 9,27:1 para los símbolos del estado WCAG. El ejemplo intencional de 1:1 se revisó por separado. Queda pendiente la prueba con lector de pantalla.

En tres navegaciones locales por tamaño, con caché HTTP del navegador desactivada, la carga inicial de fuentes pasó de 1 039 209 a 648 320 bytes, con seis precargas antes y dos después. JavaScript comprimido pasó de 149 835 a 150 447 bytes en siete archivos. El LCP del build final correspondió a la pintura del Hero en las seis navegaciones y se observó entre 116 y 368 ms a 1440 px y entre 148 y 176 ms a 390 px. El CLS máximo observado fue 0,00633. Estas observaciones corresponden a Chrome en loopback sin limitación de CPU o red.

## Fase 10E.5 — Exhibición de Reference Studio

La portada de desarrollo añade SYNAPSE, de `Church Street El` (CMA 149112), y ELYSIUM, de `Early Morning After a Storm at Sea` (CMA 106088). Creative Collections, Chromatic Lab, Contrast Playground, Game Experience Viewer y Print Collection consumen el mismo registro de cinco colecciones. Las paletas y los roles se verifican contra `data/palettes.json` y las atribuciones se cotejan con el catálogo local. Cada colección ofrece su póster cromático, pantallas, carta, pantalla de carga, atlas, ZIP y A4.

Las dos pinturas proceden de la caché local CC0 y los 16 PNG y ZIP de descarga de `outputs/reference_studio/10E.2/`. Los ZIP contienen manifiesto y créditos. Las cartas y atlas mantienen RGBA y alfa. Los A4 conservan 2480 × 3508 px y 299,9994 DPI. El sitio sirve los originales de descarga desde `public/images/`. Las pinturas y A4 se previsualizan con imágenes responsive de Next.js. [Inventario, dimensiones y SHA-256](../outputs/reference_studio/10E.5/validation/asset-integrity.json).

**Tu referencia. Tu propio universo.** describe el recorrido de Reference Studio. Su comparador permite alternar Grid y Curves y los tres niveles A/B/C con imágenes individuales del motor 10E.4.2. Usa las fuentes sintéticas de 10E.3 y solicita el original y la salida seleccionados cuando corresponde. Los ocho archivos de la demostración ocupan 164 561 bytes en total. Next.js sirve una demostración precomputada y Creative Studio conserva la generación y la carga de imágenes.

### Disponibilidad de Reference Studio

Con `NEXT_PUBLIC_REFERENCE_STUDIO_ENABLED` ausente o distinto de `true`, la sección muestra **Próximamente en Creative Studio**. En 10E.7, una vez publicados y comprobados FastAPI y Streamlit actualizados, configura `NEXT_PUBLIC_REFERENCE_STUDIO_ENABLED=true` y recompila la portada. El botón **Launch Reference Studio** usa el origen HTTPS de `NEXT_PUBLIC_STUDIO_URL` y pide seleccionar Reference Studio en la barra lateral. Streamlit mantiene la selección en la sesión. La portada conserva los enlaces generales a Creative Studio.

En la candidata 10E.6 se verificó el build con `NEXT_PUBLIC_REFERENCE_STUDIO_ENABLED=false`. Vercel usa solo URLs y flags públicos. Los secretos de servicio se configuran en Render y Streamlit. La decisión permanece NO-GO para publicar Reference Studio antes de verificar Linux y el alojamiento. [Criterios de preparación](../docs/RELEASE_READINESS.md) · [Rollback](../docs/RELEASE_ROLLBACK_PLAN.md)

### Probar la portada en local

```powershell
cd web
npm.cmd ci
npm.cmd test
npm.cmd run lint
npm.cmd run typecheck
$env:NEXT_PUBLIC_REFERENCE_STUDIO_ENABLED = 'false'
npm.cmd run build
npm.cmd run start -- --hostname 127.0.0.1 --port 3000
```

Abre `http://127.0.0.1:3000/`. Repite el build con la variable en `true` para comprobar el CTA. Establece `NEXT_PUBLIC_SITE_URL` con un origen público HTTPS de prueba antes del build para verificar canónica, sitemap y metadatos sociales. [Registro de validación](../docs/REFERENCE_STUDIO_VALIDATION.md#10e5--exhibición-web).

## Auditoría Lighthouse pendiente

Las comprobaciones automatizadas usaron Chrome headless, Resource Timing, Performance Observer y axe-core. Lighthouse CLI estaba ausente del entorno y la auditoría quedó pendiente en DevTools.

Para reproducir la auditoría Lighthouse, abre `http://127.0.0.1:3000/` en Chrome y ejecuta **Lighthouse → Navigation → Analyze page load** para **Mobile** y **Desktop**. Activa Performance, Accessibility, Best Practices y SEO. Guarda cada informe y detén el servidor con Ctrl+C. Una auditoría de producción debe usar el dominio configurado y comprobar el resultado con tecnologías de asistencia.
