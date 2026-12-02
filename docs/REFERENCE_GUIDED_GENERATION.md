# Generación guiada por referencias

Desde 10E.4.2, Composition puede elegir layouts seguros específicos de tema a partir de 35 %. Style conserva la distribución, incorpora regularidad en los ajustes de densidad y espaciado y usa el fondo canónico corregido. Las fórmulas y reglas de abajo documentan 10E.3. [Contrato vigente](ADAPTIVE_COMPOSITION_ENGINE.md).

## Uso local

`context_from_catalogue(repo, id, settings)` consulta una obra CC0 real y su paleta. Analiza la geometría de la imagen cacheada si está disponible. `context_from_reference(analyze_reference(data), settings, author=...)` usa el análisis de 10E.1. Su identificador es el hash y el campo CMA queda vacío. Los dos contextos copian los datos necesarios a estructuras inmutables y conservan las 38 características en el orden de inferencia. Con una referencia particular el contexto advierte que el contenido puede estar fuera del dominio de entrenamiento.

```python
from app.generation_context import context_from_reference
from app.guidance import CreativeContent, CreativeSettings
from app.reference_analysis import analyze_reference
from app.reference_generation import generate_kit, generate_resource

# image_bytes procede de una referencia autorizada.
settings = CreativeSettings(
    theme="AUTO", mode="strict", level="composition", influence=70,
    seed=42, variation=True,
    content=CreativeContent(game_name="Distrito de la memoria"),
)
context = context_from_reference(analyze_reference(image_bytes), settings)
title = generate_resource(context, "title")
kit = generate_kit(context)
```

`generate_resource` admite `title`, `hud`, `card`, `loading`, `components`, `poster` y `print`. Devuelve PNG y manifiesto. `generate_kit` conserva los tres PNG de kit y los dos JSON con nombres fijos, y devuelve ZIP, manifiesto y créditos. Los tamaños y modes RGB/RGBA se conservan. `print` escribe los metadatos de 300 DPI.

## Tres niveles e influencia

Se fijan los colores, roles y shares al construir el contexto. Palette Only deja los parámetros estilísticos y compositivos en cero, aunque se envíe un valor de influencia. En las pantallas y assets, con contenido y variación predeterminados, conserva las posiciones y elementos del tema. Los pósteres guiados parten de una composición editorial propia que admite un motivo procedural o una imagen autorizada.

Style define `s = influencia / 100`; para Composition se activa además `c = s`. Los dos valen cero si falta una muestra visual utilizable. Los términos siguientes quedan registrados como parámetros efectivos de render.

- La densidad de bordes normalizada es `D = min(1, 4 × edge_density)`; `K` es la complejidad de 10E.1 y `L` la luma media. La densidad de ornamento es `s × (0,65 D + 0,35 K)`. La separación usa `s × (0,65 (1 − K) + 0,35 (1 − D))`. La geometría usa `s × axial` como sesgo de orientación en trazos.
- La escala de motivo parte de 1 y resta `0,16 × separación + 0,13 × densidad + 0,08 × s × |L − 0,5| + 0,09 × c × apertura`, además de un término opcional de variación. En Style cambia la huella de los motivos y el espaciado. En Composition las regiones despejadas también afectan el espacio libre y los márgenes del póster.
- La apertura es la fracción de celdas visibles marcadas como poco detalladas. `b` es el centro horizontal de las masas claras ponderado por visibilidad. Los sesgos de posición son `c × (1,5 × (foco_x − 0,5) + 0,5 × (b − 0,5))` y `2 × c × (foco_y − 0,5)`. Cada módulo aplica su propio presupuesto en píxeles y un límite final en su región.

Los parámetros se interpolan antes de redondear posiciones a píxeles o convertir densidad en un número de detalles. Un valor de 50 es intermedio en esos parámetros. La afinidad visual y la influencia usan descriptores de píxeles, sin evaluación semántica ni métrica de similitud.

| Dirección | Title, HUD y carga | Carta y atlas | Póster y A4 |
| --- | --- | --- | --- |
| NOCTURNE | Escala de arcos, separación de navegación, desplazamiento horizontal del panel ceremonial y puntos de anclaje del HUD. | Radio y posición de la reliquia; escala e hilera de iconos. | Marco axial, motivo heráldico y posición de la placa. |
| ATLAS | Huella topográfica, separación de botones, desplazamiento acotado de la columna y paneles. | Centrados del astrolabio y del grupo de símbolos. | Lectura cartográfica, placa amplia, motivo de orientación. |
| ORBIT | Geometría de retícula, separación de navegación y reorganización limitada de consola y telemetría. | Escala del módulo y carril de iconos del atlas. | Placa técnica con emblema orbital. |
| SYNAPSE | Cantidad de ventanas y rutas, huella del viaducto, separación de módulos y desplazamiento de navegación. | Tamaño, posición y detalles del relé; hilera desplazable. | Placa urbana asimétrica y trazos del relé. |
| ELYSIUM | Escala de la luna y de los motivos laterales, separación y posición de navegación y diales. | Huella de la semilla y distribución de iconos. | Eje tipográfico centrado, placa y motivos botánicos desplazables. |

## AUTO y variaciones

La puntuación es la suma ponderada de factores normalizados. Al recomendar, la amplitud es `ancho/(ancho+alto)`, el contraste se normaliza como `min(1, 3 × std_luma)` y la simetría promedia ambos ejes. Se conservan los cinco puntajes, factores con sus pesos, alternativas y advertencias. Un empate conserva el orden del registro. Sin descriptores se devuelve 0,5 para cada tema y un aviso. La elección manual conserva la recomendación como información.

| Tema | Factores y pesos |
| --- | --- |
| NOCTURNE | Oscuridad 0,36 · simetría 0,21 · contraste 0,26 · verticalidad 0,17 |
| ATLAS | Amplitud horizontal 0,32 · complejidad cercana a 0,46 con peso 0,28 · reparto lateral 0,22 · apertura 0,18 |
| ORBIT | Bordes axiales 0,41 · simetría 0,27 · dispersión 0,16 · reparto lateral 0,16 |
| SYNAPSE | Densidad 0,38 · complejidad 0,22 · asimetría 0,17 · bordes axiales 0,13 · foco descentrado 0,10 |
| ELYSIUM | Apertura 0,32 · bordes escasos 0,28 · bordes no axiales 0,23 · simetría 0,17 |

`variation=True` genera un desplazamiento acotado y una reducción moderada del motivo a partir de semilla, hash, tema y versión del motor. Con `variation=False`, la semilla se registra y el diseño ignora la variación. La reproducibilidad corresponde al mismo entorno de Pillow y fuentes.

## Contenido, contraste y privacidad

Los límites de caracteres son 40 para videojuego, 64 para subtítulo, 36 para universo, 30 para objeto, 72 para descripción, 52 para título de póster y 36 para proyecto. Se aceptan letras latinas, números ASCII y puntuación editorial acotada. Un valor omitido conserva el título del tema correspondiente. Los campos vacíos, saltos de línea, rutas y URLs producen errores de entrada. El ajuste usa tipografías con tamaño mínimo y cajas de uno o dos renglones. Un texto que todavía exceda su caja se rechaza con un error.

Strict requiere cinco colores válidos y contraste crudo de al menos 4,5:1 para cada etiqueta auditada. Flexible permite blanco o negro auxiliar únicamente en el texto. Se comprueban los colores efectivos con una tabla acotada de Pillow y se registra el auxiliar usado. Las cartas y el atlas conservan alfa binario.

Los pósteres usan un emblema procedural por defecto. `include_original=True` y los bytes originales implican una autorización explícita para esa llamada. El hash debe coincidir con el contexto. La imagen se normaliza, se ajusta sin recortar y se cuantiza a la paleta dentro de una placa identificada. El ZIP contiene recursos del kit y trazabilidad, con la referencia original fuera del paquete.

## Evidencias

El comando `.venv/Scripts/python.exe -m scripts.generate_guided_evidence` genera dos entradas sintéticas de factura propia y las salidas de 10E.3 bajo `outputs/reference_studio/10E.3/`.

| Evidencia | Archivo |
| --- | --- |
| Cinco temas con Grid | [five-temas.png](../outputs/reference_studio/10E.3/comparison/five-temas.png) |
| Tres niveles con Curves | [niveles.png](../outputs/reference_studio/10E.3/comparison/niveles.png) |
| Influencia 0, 50 y 100 | [influencia.png](../outputs/reference_studio/10E.3/comparison/influencia.png) |
| Semillas 42 y 721 | [semillas.png](../outputs/reference_studio/10E.3/comparison/semillas.png) |
| Assets de SYNAPSE | [kit.zip](../outputs/reference_studio/10E.3/kit/kit.zip) · [manifiesto](../outputs/reference_studio/10E.3/kit/manifest.json) |
| A4 con Curves | [elysium-a4.png](../outputs/reference_studio/10E.3/editorial/elysium-a4.png) |
| Parámetros y mediciones | [registros.json](../outputs/reference_studio/10E.3/validation/registros.json) |
