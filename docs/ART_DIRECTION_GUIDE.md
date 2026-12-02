# Cinco direcciones artísticas

Las variantes de composición por tema de 10E.4.2 mantienen el vocabulario visual del registro. Los paneles adaptativos usan arquitectura gótica en NOCTURNE, cartografía en ATLAS, radar y limbo planetario en ORBIT, rutas y retícula urbana en SYNAPSE y formas lunares y diales en ELYSIUM. [Estrategias y láminas](ADAPTIVE_COMPOSITION_ENGINE.md).

Cada dirección recibe una paleta independiente del tema. Los nombres ficticios, el lenguaje tipográfico, la geometría y la distribución de información pertenecen al diseño procedural.

| Dirección | Universo | Composición y motivo |
| --- | --- | --- |
| NOCTURNE | VESPERA: NOCTURNE | Fantasía oscura, eje ceremonial, marcos y arcos góticos, tipografía Cinzel. |
| ATLAS | HORIZON ATLAS | Exploración, cartel de expedición, curvas topográficas, brújula y retícula cartográfica. |
| ORBIT | ORBIT // VECTOR 09 | Precisión aeroespacial, módulos rectangulares alineados, radar y telemetría orbital. |
| SYNAPSE | SYNAPSE // NEURAL DISTRICT | Distopía urbana, título IBM Plex Mono, bloques desplazados, silueta elevada, circuitos cortados y señalética de distrito. Space Grotesk para texto secundario. |
| ELYSIUM | ELYSIUM — BEYOND THE VEIL | Fantasía contemplativa, eje sereno, arcos abiertos, luna y brotes gemelos. Cormorant Garamond e itálica para la jerarquía editorial. |

## SYNAPSE

La portada enfrenta un título de gran cuerpo y una navegación escalonada con un viaducto procedural a la derecha. El HUD sitúa integridad y energía en la esquina superior izquierda, el enrutamiento y la conexión en la columna derecha y cuatro módulos en la base. La carta representa un Cortex Relay. La carga se divide en sectores con 18 de 25 activos como muestra del 72 %. Los cortes de panel y la misma geometría de circuito se repiten en el atlas.

Origen cromático registrado en el catálogo. **CMA 149112, Church Street El**, Charles Sheeler (American, 1883–1965), 1920, accesión `1977.43`, CC0. La organización diagonal del ferrocarril elevado y los bloques de luz entre estructuras oscuras se aprecian en el análisis de la miniatura local. Las zonas tienen luma media aproximada entre 0,24 y 0,61. La saturación HSV media ponderada de la paleta es 0,283 y el contraste máximo es **10,1313:1**. Las masas cálidas encajan con señalética urbana y el diseño funciona con la misma retícula bajo otras paletas. [Imagen CMA Open Access](https://openaccess-cdn.clevelandart.org/1977.43/1977.43_web.jpg).

| HEX | Share exacto |
| --- | ---: |
| `#211C1D` | 0,29602273 |
| `#503830` | 0,20473485 |
| `#CD9A7F` | 0,19450758 |
| `#816559` | 0,15795455 |
| `#DDC5AB` | 0,14678030 |

## ELYSIUM

La portada centra una luna con arcos y tallos, un nombre editorial y navegación horizontal. El HUD deja libre el centro y distribuye tres indicadores circulares en la base. La carta muestra una semilla lunar y la carga una travesía al 72 % de muestra. Los paneles curvos y los símbolos lunares forman el atlas. Los pósteres usan papel claro, espacio alrededor de la obra y un marco de arcos suaves.

Origen cromático registrado en el catálogo. **CMA 106088, Early Morning After a Storm at Sea**, Winslow Homer (American, 1836–1910), 1900, accesión `1924.195`, CC0. La miniatura local conserva masas suaves de cielo y franjas más densas de oleaje. Las zonas tienen luma media aproximada entre 0,28 y 0,55. La saturación HSV media ponderada es 0,029 y el contraste máximo es **7,2938:1**. El gris luminoso admite el espacio negativo y mantiene una pareja Strict legible. [Imagen CMA Open Access](https://openaccess-cdn.clevelandart.org/1924.195/1924.195_web.jpg).

| HEX | Share exacto |
| --- | ---: |
| `#858381` | 0,31848958 |
| `#6A6C6A` | 0,22057292 |
| `#B1AEAA` | 0,20182292 |
| `#212120` | 0,15208333 |
| `#454745` | 0,10703125 |

## Uso y revisión

La biblioteca reutiliza la resolución de roles, el texto binario, el renderizado sin recorte de la obra y el empaquetado ZIP. Los diseños nuevos están en `app/direction_render.py` y `app/direction_print.py`. En el póster de SYNAPSE A4, los swatches pasan al carril lateral. En ELYSIUM A4, la obra se antepone al título. Los dos pósteres conservan la obra completa y declaran sus muestras, proporciones, roles y créditos.

En el flujo local de 10E.3, los cinco temas aceptan un contexto guiado. Sus parámetros actúan dentro de las regiones del diseño. Title, HUD, carta, carga y atlas reutilizan sus composiciones de base. Los pósteres guiados tienen placas editoriales con emblemas originales o una imagen que el usuario autoriza explícitamente. [Controles por tema y evidencias de 10E.3](REFERENCE_GUIDED_GENERATION.md).

Para la comparación se usó la misma obra y paleta **CMA 141168**, con Strict y 1920 × 1080 px en los diez originales. Los colores fueron `#313935`, `#445047`, `#D1DACF`, `#A5C1C1` y `#677362`. La prueba compara diferencias de píxel a partir de muestras reducidas. La aprobación visual del propietario queda pendiente.

| Revisión | Archivos |
| --- | --- |
| SYNAPSE | [Title](../outputs/reference_studio/10E.2/synapse/title.png) · [HUD](../outputs/reference_studio/10E.2/synapse/hud.png) · [A4](../outputs/reference_studio/10E.2/synapse/print-a4.png) |
| ELYSIUM | [Title](../outputs/reference_studio/10E.2/elysium/title.png) · [HUD](../outputs/reference_studio/10E.2/elysium/hud.png) · [A4](../outputs/reference_studio/10E.2/elysium/print-a4.png) |
| Paleta común | [Cinco Title Screens](../outputs/reference_studio/10E.2/comparison/title-five-directions.png) · [Cinco HUD](../outputs/reference_studio/10E.2/comparison/hud-five-directions.png) |
| Auditoría de artefactos | [Dimensiones, metadatos y contraste](../outputs/reference_studio/10E.2/validation/audit.json) |
