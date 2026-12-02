# Dirección de arte — Palette Forge Studio
**Posicionamiento:** herramienta de preproducción visual, no una landing page genérica. *From museum to game-ready color*. Identidad sobria, editorial, técnica, inspirada en software creativo profesional. La identidad del Studio es independiente de la paleta de cada pintura.

## Sistema visual de la aplicación
- Shell oscuro carbón, superficies discretas, líneas finas, márgenes amplios; un único acento cobre/ámbar. Sin gradientes decorativos, neon gratuito, tarjetas excesivas, emojis ni sombras voluminosas. Mostrar la obra como protagonista.
- Tipografía: sans de interfaz (system font o Inter bajo OFL) y serif editorial (Georgia o una alternativa libre) para títulos de posters/menús; monoespaciada para HEX y métricas. No descargar tipografías a runtime; si se incorpora una fuente libre, guardar licencia y fuente en `resources/fonts/`. Fallback multiplataforma (DejaVu/Arial o fuentes del sistema según disponibilidad). No incluir fuentes propietarias en ZIP.
- Rejilla: escala de 4/8 px; 16/24/32 para espacios; radio 4/8, bordes 1 px; tamaños 12,14,16,20,28,36. Jerarquía clara, etiquetas breves en español, nombres técnicos coherentes en inglés. Usar `design/tokens.json` como referencia para configuración Streamlit. Preferir componentes nativos; CSS local acotado sin scripts, CDN ni depender de selectores internos frágiles.
- Layout desktop: sidebar estrecha (selector de colección/filtros/paginación), zona principal (obra + paleta y proporciones), inspector (datos, contraste, predicción), pestañas `Overview / Game Screens / Asset Kit / Print / Model Lab` o traducción uniforme. En pantallas estrechas apilar columnas. Mantener foco de teclado, texto visible, estados loading, empty, error con acción de reintento, selección sin reiniciar todo.
- La interfaz usa HTTP con tiempos de espera y errores claros. La caché TTL cubre lista y metadatos públicos. Las descargas contienen bytes reales y los PNG se generan bajo demanda. Reference Studio utiliza el selector nativo con arrastre para una imagen de referencia.

## Arte del producto generado
Las cinco muestras RGB exactas son el único conjunto de colores de title/HUD/kit (transparencia de assets permitida, RGB de píxeles opacos del conjunto). No usar filtros, gradientes, sombras, opacidades sobre fondos ni antialias que creen colores adicionales en pantallas estrictas. Pillow puede dibujar texto con máscara binaria para asegurar colores exactos; diseñar a resolución final, sin reescalar PNG estricto. Verificar píxeles contra paleta, ignorando solo alfa cero en componentes transparentes. Poster de obra conserva colores originales de la pintura y neutros editoriales permitidos.
- `dark`, `light`, `accent` de la obra son roles semánticos; roles funcionales `surface`, `primary`, `text_on_surface`, `text_on_primary` se eligen por contraste >=4.5:1; no asumir que accent es legible. Cuando un color intermedio no permite texto, usarlo para ornamento sin texto. Cada texto normal, incluido pie, consejo, números, botones, etiquetas, debe pasar. Medir y registrar cada par, no solo fondo general. Si máximo <4.5, error explícito según DATA_CONTRACTS.
- Composición repetible con formas, marcos y motivos procedurales en Pillow. El motor local reúne `NOCTURNE` (fantasía oscura y arcos góticos), `ATLAS` (exploración y topografía), `ORBIT` (ciencia ficción y módulos orbitales), `SYNAPSE` (distrito urbano, circuitos y bloques asimétricos) y `ELYSIUM` (fantasía contemplativa, lunas y formas botánicas). Los referentes cromáticos, las diferencias de composición y las evidencias se registran en [la guía de arte](docs/ART_DIRECTION_GUIDE.md).

## Entregables visuales exactos
| Producto | Tamaño | Composición y criterio |
|---|---|---|
| Poster básico | 1240×1754 | obra completa sin recortar, título/artista/fecha/accesión, tira proporcional, 5 swatches HEX + %, roles, fuente CC0, texto medido |
| Title | 1920×1080 | título original de demo, subtítulo, 3 botones, foco visible, fondo abstracto; margen seguro 64 |
| HUD | 1920×1080 | barras vida/energía, números, minimapa esquemático, 4 slots, panel de estado; áreas centrales despejadas |
| Card | 512×768 RGBA | marco, icono geométrico original, nombre y atributos demostrativos; todos legibles; export individual |
| Loading | 1920×1080 | emblema original, título, barra al 72% como demo, texto de ayuda; no fingir progreso real |
| Components | 1024×1024 RGBA | atlas de botón normal/foco, panel, barra, 4 iconos; separación 16; celdas declaradas en manifest |
| Print | 2480×3508 | A4 300 dpi, composición editorial distinta del poster básico, márgenes 120, tipografía detallada, créditos y contraste |

### Kit mínimo viable (opc. 6)
Card + loading + components atlas + ZIP descargable. Manifest con tamaños, posiciones de cada elemento del atlas, roles y procedencia; `credits.json` con metadatos CC0. No hace falta exportar sprites individuales adicionales. No usar Unreal/Unity/Blender para generarlos; pueden importarse luego como PNG. Los marcos no contienen logos ni personajes ajenos.
### Poster de impresión (opc. 10)
Debe diferenciarse del obligatorio por composición editorial, jerarquía y preparación para impresión, no solo aumentar resolución. Mostrar en SO3 el tamaño y los dpi reales junto a vista. PNG evita dependencias PDF.
### Streamlit (opc. 8)
SO2 muestra selección de obra, datos/PNG consumidos de API y una interacción real. SO1 muestra kit integrado y exportación real. No puntuar opcionales por número de imágenes: cada uno vale 5 por integración, evidencia y justificación.

Reference Studio aparece después de Art Gallery. Reutiliza el encabezado editorial, las muestras y las superficies oscuras con acento ámbar. La zona de trabajo ordena referencia, paleta, afinidades, configuración y resultado. La barra lateral identifica la fuente y sincroniza la dirección y el modo. El bloqueo de Strict informa el contraste y ofrece activar Flexible mediante un botón. Las cifras de afinidad describen propiedades visuales heurísticas. La referencia incorporada con consentimiento en un póster guiado se cuantiza a los cinco colores.

### Exhibición web · 10E.5

Creative Collections conserva capítulos editoriales con pintura, datos, franja cromática y renders. Las composiciones alternan el orden de las imágenes y los textos. ELYSIUM dispone sus dos pantallas en un díptico cuando hay espacio. El comparador reúne referencia y paleta junto a un único render. Su selector y grupo de radios nativos permiten recorrer A/B/C con teclado, muestran el nivel seleccionado con acento dorado y anuncian el cambio de tema y estrategia. En móvil se apilan el original y el render. [Guía web](web/README.md#fase-10e5--exhibición-de-reference-studio).

## Quality gate visual

Para Composition, revisar título, motivo y navegación como regiones independientes. El HUD usa la periferia y reserva el área central para el juego. La paleta y el contraste se comprueban después de dibujar y reubicar. Verificar la continuidad de las siluetas ancladas al borde del lienzo. [Criterios del motor adaptativo](docs/ADAPTIVE_COMPOSITION_ENGINE.md).
1. Revisar tres obras reales a tamaño completo y en miniatura. Sin clipping, textos cortados, solapamientos, placeholders o márgenes inconsistentes. `textbbox` para medir y wrap/reducir fuente con mínimo definido.
2. Validar tamaño, PNG decodificable, color exacto donde aplica, contraste >=4.5 para cada texto, créditos presentes, consistencia entre title/HUD/kit.
3. Captura real S12 con montaje + tabla de contrastes; SO1–SO3 reales. No confundir una referencia artística con salida del programa.
