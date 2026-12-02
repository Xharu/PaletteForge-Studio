# Análisis de imágenes de referencia

## Entrada y muestras

El motor admite PNG, JPEG y WebP estáticos por su contenido. Aplica la orientación EXIF antes de muestrear, convierte perfiles ICC válidos a sRGB y descarta los metadatos del ráster de trabajo. Ante un ICC inválido, incompatible o superior a 1 MiB, aplica la conversión base de Pillow y registra `ICC_PROFILE_IGNORED`. Para CMYK sin perfil avisa que la conversión es aproximada. El PNG gris de 16 bits se escala a 8 bits con el rango completo.

Para la paleta se conserva el aspecto dentro de 80 × 320 px. El muestreo por vecino más cercano comprueba que existan cinco colores visibles distintos antes de la interpolación bilineal. Así se evita que los bordes interpolados conviertan una imagen de menos de cinco colores en una candidata válida. Detalles pequeños pueden quedar fuera de esa muestra. Se excluyen los píxeles con alfa inferior a 128. Una imagen totalmente transparente o que no produce cinco centros efectivos distintos devuelve `INSUFFICIENT_VISIBLE_COLORS`, sin duplicar muestras ni fabricar relleno.

## Paleta y características

- K-means usa `k=5`, 10 inicializaciones y semilla 42. Las proporciones son el número de píxeles del clúster dividido por el total visible y se normalizan al canonizar. Se ordenan por proporción descendente y RGB ascendente en empates.
- El color dominante es el primero en ese orden. Los otros cuatro son secundarios, y se proponen como candidatos a acento según su saturación HSV. Los roles `dark`, `light` y `accent` reutilizan las reglas del catálogo.
- La temperatura es un índice entre −1 y 1, calculado como el promedio ponderado de `(R−B)/(R+B)`. Cuando `R+B=0`, la contribución es cero. Los valores positivos destacan el componente cálido relativo y los negativos el frío. La diversidad de la paleta es `−Σ(p × ln(p))/ln(5)`.
- Las 38 características usan el orden `FEATURE_NAMES` y los tipos y rangos de `app/palette.py`. El análisis incluye `EXPERIMENTAL_OUT_OF_DISTRIBUTION` para quien consuma las características con los modelos entrenados sobre pinturas. El análisis de esta fase entrega las features para inferencia posterior.
- Se evalúan los 20 pares ordenados con luminancia y razón WCAG. Se registran el máximo y los pares que superan o igualan AA (4.5:1) y AAA (7:1) para texto normal, antes de cualquier redondeo. Una imagen de contraste insuficiente se puede analizar y devuelve las listas correspondientes vacías.

## Descriptores visuales heurísticos

Una segunda muestra, de hasta 160 × 160 px, usa luma sRGB de Pillow (`L/255`), saturación HSV promedio y desviación estándar de luma como contraste global. Las masas oscuras son los píxeles con luma ≤ 1/3 y las claras los de luma ≥ 2/3. Las estadísticas consideran píxeles visibles.

Un borde es un píxel con magnitud de diferencias hacia los vecinos visibles derecho e inferior de al menos 0,12. La densidad usa como denominador los píxeles que tienen al menos un vecino válido en esas direcciones. La complejidad promedia esa densidad y la diversidad cromática. La posición focal es el centroide de bordes ponderado por su magnitud, en coordenadas normalizadas desde la esquina superior izquierda.

La simetría se estima como uno menos la diferencia absoluta media de luma en píxeles visibles que se solapan con su reflejo. La fracción de bordes axiales usa `min(dx,dy) ≤ 0,25 × max(dx,dy)` para describir estructura aproximadamente ortogonal. Las estimaciones sin soporte devuelven `null`. La cuadrícula 3 × 3 asigna los píxeles visibles al centro RGB más cercano y registra sus proporciones y densidad. Una celda con al menos 50 % de cobertura y hasta 8 % de densidad de bordes se marca como despejada. Si la segunda muestra pierde toda cobertura, sus descriptores se marcan como no disponibles.

Estas estimaciones describen la estructura de píxeles. Se pueden usar para adaptar ornamentación o composición en una fase posterior.

## Perfil estructural · 10E.4.2

`visual.structure` añade la tangente Sobel de cuatro direcciones, evidencia de bordes, centro y repartición de actividad, región focal, apertura y periodicidad por eje. `orientation` es nulo con evidencia insuficiente y `mixed` cuando ninguna dirección domina. `mass_center` es nulo con actividad nula. `axis_aligned_edge_fraction` del análisis original se conserva para clientes históricos. AUTO consume la medición con signo cuando hay evidencia. La paleta y las 38 features ML conservan su contrato. [Métodos y límites](ADAPTIVE_COMPOSITION_ENGINE.md#descriptores-y-recomendación).
