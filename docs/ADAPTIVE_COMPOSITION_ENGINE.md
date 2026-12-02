# Motor de composición adaptativa · 10E.4.2

El motor `10E.4.2/1` toma decisiones de layout para Title y HUD a partir de un perfil estructural acotado. La paleta, las 38 features de inferencia y la dirección artística conservan sus contratos. El catálogo histórico usa sus renderizadores habituales y las rutas de referencia mantienen multipart.

## Corrección de coordenadas

ORBIT, ATLAS y NOCTURNE dibujan sus ilustraciones existentes en el lienzo canónico de 1920 × 1080. El fondo se remuestrea a la región guiada con vecino más cercano para conservar los colores exactos. Posición, radio y órbitas del planeta sufren la misma transformación. Los fondos ATLAS y ORBIT del HUD conservan el ancho y se anclan al último píxel al adaptar su altura. La silueta orbital recortada por el borde exterior forma parte del horizonte. Las estrategias ORBIT nuevas dibujan un limbo en la franja inferior con el mismo anclaje. SYNAPSE usa su geometría urbana y ELYSIUM sus motivos lunares. En las estrategias nuevas, la ilustración de título se ajusta dentro de su región independientemente de texto y controles.

## Descriptores y recomendación

Sobre la muestra de hasta 160 × 160 se aplica Sobel con signo y una máscara de vecindad 3 × 3 visible. Se rota 90° la normal del gradiente para obtener la tangente del borde. El histograma ponderado por magnitud agrupa horizontal, diagonal descendente, vertical y diagonal ascendente, en intervalos de 45°. Con menos de 12 muestras de borde la salida es indeterminada. Con evidencia suficiente y una orientación que aporte menos del 55 % se registra orientación mixta.

La actividad combina magnitud y desviación absoluta de luma respecto a la mediana visible. Produce un centro ponderado, actividad por mitades y nueve regiones con densidad, concentración y zonas despejadas. Se estima periodicidad horizontal y vertical con autocorrelación de perfiles de energía por eje. Se requieren al menos tres picos de energía y soporte de un segundo múltiplo del período. La regularidad modular es la media geométrica de ambos ejes. Estas medidas describen regularidad y dispersión en la muestra. Los períodos se expresan en píxeles de la muestra. `tendencies` proporciona señales centrales, horizontales, verticales, asimétricas, diagonales, modulares, orgánicas y contemplativas. Las dos últimas aproximan dispersión angular, periodicidad y apertura. [Contrato de análisis](REFERENCE_ANALYSIS.md).

AUTO pondera regularidad modular, ortogonalidad y simetría para ORBIT. SYNAPSE pondera densidad, diagonalidad, asimetría y densidad sin organización modular. ELYSIUM favorece apertura, escasez de bordes y orientación distribuida. NOCTURNE pondera oscuridad, contraste, verticalidad y simetría. ATLAS combina formato panorámico, bordes horizontales, complejidad media y regiones despejadas. La recomendación se calcula antes de la selección de layout. El ranking conserva contribuciones y pesos para que las decisiones puedan revisarse.

## Reglas de layout

| Tema | Estrategias Title y HUD | Decisión |
| --- | --- | --- |
| NOCTURNE | Santuario central, arquitectura lateral, nave monumental | Prioriza actividad lateral o diagonal, después borde vertical y, finalmente, el eje central. |
| ATLAS | Panorama horizontal, ruta diagonal, cartografía modular | Prioriza diagonal, después regularidad modular o eje vertical y, finalmente, franja panorámica. |
| ORBIT | Núcleo central, telemetría lateral, órbita asimétrica | Prioriza diagonal, después actividad lateral o modular y, finalmente, núcleo central. |
| SYNAPSE | Retícula urbana, distrito escalonado, flujo diagonal | Prioriza diagonal, después actividad lateral y, finalmente, módulos urbanos. |
| ELYSIUM | Santuario lunar, asimetría orgánica, horizonte contemplativo | Prioriza actividad lateral o diagonal y después zonas despejadas. El santuario cubre el perfil restante. |

Las regiones de cada estrategia son declarativas. El renderer comparte ajuste tipográfico, contraste y botones, y utiliza motivos, instrumentos y tipografías propios del tema. La elección puede mover el título, cambiar entre fila, columna, cuadrícula y escalones, redistribuir los paneles e invertir un layout lateral. Se considera lateral un centro de actividad a 0,04 o más del eje. Modularidad de al menos 0,37 y apertura de al menos 0,55 habilitan las reglas correspondientes. Los layouts laterales colocan la ilustración del lado de mayor peso y la interacción al otro lado, según las regiones de cada estrategia.

La validación exige márgenes mínimos de 64 px, separación de 20 px entre regiones y tamaño mínimo por región. El rectángulo central de juego del HUD, de (580, 320) a (1340, 750), queda libre de paneles. El ajuste de texto verifica la superficie efectiva antes de dibujar, mide el contraste y comprueba que capas posteriores no cubran los glifos. La ornamentación puede superponerse deliberadamente dentro de su propia región.

## Niveles, exportaciones e integración

- **Palette Only** aplica los colores y usa la estructura base. A 0 %, Style y Composition reproducen el mismo PNG con tema, semilla, variación y contenido iguales. AUTO usa su ranking actualizado en los tres niveles.
- **Style** modifica densidad, espaciado, trazos y escala de motivos de forma continua antes del redondeo. Regularidad contribuye a densidad y ritmo. Conserva la distribución principal.
- **Composition** combina Style con sesgos espaciales. A partir de 35 %, si hay centro de actividad, elige un layout de pantalla. El cambio discreto evita interpolar regiones incompatibles. Por debajo de 35 % conserva el layout base con desplazamientos acotados. 100 % aplica la máxima adaptación del perfil y de las regiones seguras. La influencia regula el motor y carece de interpretación como similitud medida.

Carta, pantalla de carga, atlas y póster reciben sesgos de foco y masa, escala y ritmo dentro de sus layouts propios. El montaje consentido mantiene el tratamiento de hash y paleta. El ZIP añade metadatos por recurso, conserva nombres y créditos y sigue transportando sus manifiestos. Los manifiestos de referencia añaden `visual_profile` y `composition`. Las respuestas de descarga añaden encabezados de estrategia, motivo de decisión, reflejo, escala y densidad. Streamlit muestra un resumen y deja los detalles en el análisis descargable. Tema, modo, nivel e influencia siguen formando parte de la firma de invalidación.

## Evidencia y límites

Los resultados reproducibles se generan con el siguiente comando sobre las referencias sintéticas existentes.

```powershell
.\.venv\Scripts\python.exe -m scripts.record_adaptive_composition
```

[Orientaciones](../outputs/reference_studio/10E.4.2/comparisons/orientation.png) · [Corrección ORBIT](../outputs/reference_studio/10E.4.2/comparisons/orbit-fix.png) · [Estrategias](../outputs/reference_studio/10E.4.2/comparisons/strategies.png) · [Influencia](../outputs/reference_studio/10E.4.2/comparisons/influence.png) · [Validación](REFERENCE_STUDIO_VALIDATION.md).

Las formas se eligen entre estructuras del tema y los descriptores son heurísticos. Un objeto pequeño, el ruido o un patrón de escala inferior a la muestra pueden alterar o perder peso. La periodicidad puede responder a franjas y motivos repetidos distintos de una retícula. Los límites medidos en Windows requieren validación en una instancia Linux de tamaño conocido antes de publicar. Falta una evaluación visual con referencias variadas del propietario.
