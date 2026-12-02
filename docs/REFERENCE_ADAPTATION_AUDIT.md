# Auditoría de adaptación de referencia · 10E.4.1

Este diagnóstico documenta la versión anterior del motor. Las correcciones y estrategias de la siguiente fase se registran por separado. [Motor adaptativo 10E.4.2](ADAPTIVE_COMPOSITION_ENGINE.md).

**Dictamen.** Reference Studio sí adapta rasgos visuales de la referencia. Style modifica de manera perceptible algunos motivos y la separación de controles. Composition añade desplazamientos acotados y, cuando detecta regiones despejadas, reduce más los motivos. La adaptación es **parcialmente efectiva**. En los recursos muestreados, la diferencia entre Style y Composition resulta demasiado conservadora para prometer dos tratamientos compositivos claramente distintos. En Grid, parte del cambio visible es un defecto de recorte. En Curves, el tratamiento conserva coherentemente la calma de ELYSIUM, pero la jerarquía y las masas principales apenas cambian.

## Metodología

Se inspeccionaron las dos referencias sintéticas antes del análisis. Grid presenta rectángulos repetidos, una masa oscura a la izquierda y una línea quebrada que asciende de abajo a la izquierda hacia el tramo horizontal superior. Curves concentra grandes arcos y un disco claro hacia la izquierda y deja dos esquinas amplias de baja densidad de bordes.

Cada comparación A/B/C conserva imagen y hash, paleta y proporciones, tema AUTO resuelto, Strict, semilla 42, copy predeterminado, variaciones desactivadas, 1920 × 1080 y motor `10E.3/1`. A emplea Palette Only, B Style al 100 % y C Composition al 100 %. Se verificó en cada manifest que tema y paleta fueran los esperados. Se compararon PNG a resolución nativa con Pillow y NumPy y se inspeccionaron las láminas. La lectura visual corresponde a estos ejemplos y a una revisión técnica individual.

## Observaciones del análisis y uso real

| Medida | Grid | Curves | Uso |
| --- | ---: | ---: | --- |
| Luma media | 0,2451 | 0,3930 | Escala del motivo y oscuridad para AUTO. |
| Saturación media | 0,4480 | 0,2774 | Descriptiva, sin entrada directa en guía o AUTO. |
| Desviación estándar de luma | 0,1751 | 0,2868 | Contraste global normalizado para AUTO. Es diferente del contraste de texto. |
| Densidad de bordes | 0,1693 | 0,0286 | Densidad y separación. AUTO y la guía usan `min(1, 4D)`. |
| Complejidad | 0,4699 | 0,4601 | Densidad y separación. Promedia diversidad de paleta y densidad de bordes. |
| Simetría izquierda/derecha y arriba/abajo | 0,8000 / 0,8740 | 0,6437 / 0,7857 | El promedio puntúa AUTO. La diferencia absoluta de luma tolera asimetrías de estructura en áreas poco contrastadas. |
| Bordes clasificados como axiales | 0,7634 | 0,5019 | AUTO y trazos ornamentales. |
| Foco aproximado x/y | 0,5329 / 0,5031 | 0,4617 / 0,5400 | Centroide ponderado de bordes. Alimenta los sesgos y el factor de foco de SYNAPSE. |
| Centro horizontal de masas claras | 0,5848 | 0,3701 | Derivado de luma y visibilidad por celda. Se combina con el foco para desplazar bloques. |
| Apertura de celdas, aproximación al espacio negativo | 0 de 9 | 9 de 9 | AUTO, escala en Composition y margen editorial. Es un recuento por baja densidad de bordes. Curves muestra cómo también incluye celdas llenas por superficies uniformes. |
| Ancho relativo `w/(w+h)` | 0,6154 | 0,4231 | AUTO. Describe la relación de aspecto, no la orientación del contenido. |
| Cobertura visible / fracción oscura / fracción clara | 1 / 0,8231 / 0,0354 | 1 / 0,5275 / 0,2719 | Resúmenes descriptivos. La cobertura de cada celda sí interviene en apertura y balance. |

La malla 3 × 3 registra luma, bordes, cobertura, proporciones RGB y marca de bajo detalle. La guía reduce esa información a apertura y balance horizontal. Los porcentajes cromáticos locales no asignan bloques del diseño. Tampoco hay centro de masa vertical independiente, histograma de orientaciones con signo, detección de líneas, curvatura, motivos repetidos, objetos, estilo semántico o plano de composición. En particular, la diagonal de Grid no se detecta explícitamente. El estimador de axialidad compara diferencias hacia dos vecinos inmediatos y puede clasificar como axiales bordes diagonales rasterizados.

Grid reprodujo los cinco colores y proporciones internas **#384456 0,444 · #121924 0,36575 · #9A6049 0,0805 · #587F8C 0,0775 · #C9BFAC 0,03225**. El contraste máximo fue 9,688354:1, que Studio muestra como 9,69:1. Curves alcanzó 14,488247:1. El registro conserva RGB, fracciones completas, pares, descriptores, nueve celdas por referencia y las 38 características. [Análisis íntegro](../outputs/reference_studio/10E.4.1/metrics/analysis.json).

## AUTO

| Tema | Grid | Curves |
| --- | ---: | ---: |
| NOCTURNE | 0,6495 | 0,6904 |
| ATLAS | 0,6568 | 0,7582 |
| ORBIT | **0,7235** | 0,6588 |
| SYNAPSE | 0,4949 | 0,2741 |
| ELYSIUM | 0,2871 | **0,8040** |

El resultado fue estable en A/B/C. Para Grid, el peso 0,41 de axialidad aportó 0,3130 a ORBIT y el peso 0,27 de simetría aportó 0,2260. Reparto lateral y dispersión aportaron 0,1329 y 0,0516. SYNAPSE valoró densidad con peso 0,38 y contribución 0,2574, complejidad con 0,22 y 0,1034, asimetría con 0,17 y 0,0277, axialidad con 0,13 y 0,0992, y foco descentrado con 0,10 y 0,0072. La línea y la trama técnica pueden recordar a SYNAPSE a un diseñador. El modelo premia mucho la ortogonalidad y la simetría global en ORBIT y carece de señales de repetición, trayectoria y desequilibrio de masas con las que separar mejor los dos temas. En Curves, ELYSIUM gana por apertura completa y densidad baja, junto con axialidad intermedia y simetría. Todos los valores son afinidades heurísticas. [Valores, pesos y contribuciones de los diez puntajes](../outputs/reference_studio/10E.4.1/metrics/auto.json).

## A/B/C y parámetros efectivos

| Referencia y recurso | A↔B, píxeles | B↔C, píxeles | A↔C, píxeles | A↔C, MAE / MSE RGB | A↔C, variación de histograma |
| --- | ---: | ---: | ---: | ---: | ---: |
| Grid Title | 11,72 % | 4,68 % | 14,02 % | 8,90 / 813,61 | 0,50 % |
| Grid HUD | 11,21 % | 1,95 % | 12,18 % | 6,21 / 401,18 | 0,95 % |
| Curves Title | 1,63 % | 1,52 % | 1,97 % | 2,90 / 472,84 | 0,50 % |
| Curves HUD | 0,98 % | 0,99 % | 1,15 % | 1,96 / 357,09 | 0,20 % |

Píxeles distintos cuenta cualquier canal diferente. MAE y MSE se calculan por canal en la escala 0–255. La variación del histograma es la mitad de la distancia L1 entre frecuencias normalizadas. El archivo de métricas incluye SHA-256 en los manifiestos, cajas de diferencias, histogramas y 12 regiones por pareja. SSIM queda omitido porque el entorno carece de scikit-image. Los porcentajes no son umbrales de calidad perceptual. [Métricas RGB y por región](../outputs/reference_studio/10E.4.1/metrics/comparisons.json) · [Manifiestos y SHA-256](../outputs/reference_studio/10E.4.1/metrics/render-manifests.json).

| Parámetro | Grid A/B/C | Curves A/B/C | Lectura visual |
| --- | --- | --- | --- |
| Densidad | 0 / 0,605 / 0,605 | 0 / 0,235 / 0,235 | Trazos y ventanas discretos según tema. |
| Geometría | 0 / 0,763 / 0,763 | 0 / 0,502 / 0,502 | Ajusta alcance de trazos secundarios en consumidores. No reconstruye diagonales. |
| Espaciado | 0 / 0,457 / 0,457 | 0 / 0,661 / 0,661 | ORBIT Title aumenta unos 6 px el paso de botones. ELYSIUM conserva la alineación principal y ajusta huecos. |
| Escala | 1 / 0,828 / 0,828 | 1 / 0,855 / 0,765 | Grid conserva escala de B a C. Curves reduce la luna y el emblema lateral. |
| Sesgo horizontal | 0 / 0 / +0,092 | 0 / 0 / −0,122 | ORBIT Title mueve la consola 9 px a la derecha. ELYSIUM mueve los botones unos 18 px a la izquierda. |
| Sesgo vertical | 0 / 0 / +0,006 | 0 / 0 / +0,080 | Redondea a 0 px en la consola de ORBIT y a 1 px en la navegación de ELYSIUM. |
| Margen | 0 / 0 / 0,2 | 0 / 0 / 1 | El parámetro solo tiene consumidor directo en el póster editorial. |

La tabla completa incluye valores base, diferencias absolutas, relativas cuando el denominador es distinto de cero, elementos afectados y efecto observado. Los tamaños tipográficos y las zonas principales conservaron su jerarquía. Grid concentra el cambio del Title en el centro derecho, con 49,90 % de píxeles modificados en la celda central derecha de A a B. Curves concentra los cambios en el emblema y la botonera del Title y en la fila inferior del HUD. La organización de grandes masas no cambia de forma equivalente al movimiento visto en las referencias. [Parámetros efectivos](../outputs/reference_studio/10E.4.1/metrics/parameters.csv) · [Mapas de diferencias y resumen visual](../outputs/reference_studio/10E.4.1/comparisons/difference-overview.png).

## Influencia, recorte y legibilidad

En Grid y Curves, para Title y HUD, las ocho series Style/Composition a 0/25/50/75/100 conservaron el PNG de A a 0 %. Los parámetros continuos coincidieron con la interpolación lineal definida antes de cuantizar. Los saltos en posiciones y recuento de detalles aparecen al redondear. En Grid Title Composition los cambios entre peldaños fueron 6,57 %, 6,68 %, 6,48 % y 5,84 %. En Curves HUD Composition fueron 0,83 %, 0,69 %, 0,72 % y 0,72 %. El movimiento y la ortogonalidad fueron perceptibles en Grid, y la escalera de Curves fue más sutil.

**Defecto visible en ORBIT.** El fondo se vuelve a dibujar en un lienzo reducido, pero el centro y el radio del planeta se mantienen fijos en x=1350 y r=265. En Grid al 100 %, el lienzo de fondo tiene 1590 px de ancho y el planeta llega a x=1615. Los anillos llegan más lejos. Se pierde parte del planeta por su lado derecho en B y C. El horizonte del HUD termina en un borde horizontal interior al pegar su capa, lo que altera su continuidad. ATLAS también dibuja puntos fijos de cordillera en una capa reducida. Por eso su variación de píxeles refleja principalmente el recorte y la recolocación de la masa de fondo. [Lámina de influencia](../outputs/reference_studio/10E.4.1/comparisons/influence.png).

En la inspección visual de las láminas, texto y controles conservaron legibilidad y no se observaron superposiciones accidentales entre ellos. Los desplazamientos de paneles ORBIT se acotan en código. El manifiesto de contraste carece de cajas de geometría y este estudio no valida programáticamente todas las colisiones ni todos los límites seguros. Las 72 pantallas Strict son PNG válidos de 1920 × 1080, con colores opacos dentro de la paleta y contraste mínimo auditado de 5,4155:1. Carta y atlas del kit Grid mantuvieron alfa binario y el ZIP pasó CRC. Las proporciones de paleta se conservan como datos de referencia. La cobertura de cada color en el render depende de la composición. [Controles cromáticos](../outputs/reference_studio/10E.4.1/metrics/controls.json).

## Cinco direcciones con Grid

| Tema | A↔C Title / HUD | Consumo de guía y efecto |
| --- | ---: | --- |
| NOCTURNE | 25,42 % / 3,80 % | Capa de arcos, trazos comunes, botones y anclajes. Cambia el encuadre monumental. Conserva la simetría y el centro ceremonial. |
| ATLAS | 35,11 % / 17,39 % | Cordillera, retícula, botones y paneles. Mayor cambio de área, con fuerte peso del redibujo de fondo. |
| ORBIT | 14,02 % / 12,18 % | Escena orbital y telemetría con capa común, separación y pequeñas traslaciones. Mantiene la identidad técnica, con el defecto de recorte descrito. |
| SYNAPSE | 13,97 % / 1,00 % | El Title escala ciudad y ajusta ventanas y menú. El HUD consume densidad en rutas y separación en slots. El desplazamiento lateral se limita a valores no negativos. Sus grandes paneles no cambian de topología. |
| ELYSIUM | 1,86 % / 1,07 % | Escala de luna y motivos botánicos, trazos discretos, botones y diales. La adaptación respeta el espacio editorial y apenas altera la silueta general. |

La tipografía, los motivos y la estructura del tema siguen reconocibles. La guía es común. NOCTURNE, ATLAS y ORBIT comparten la transformación de capa con ilustración propia. SYNAPSE y ELYSIUM tienen consumidores específicos y secciones fijas. No existe una reinterpretación de composición específica por tema. Por coherencia temática, la ciudad técnica de SYNAPSE es una lectura defendible para Grid, y el espacio sereno de ELYSIUM encaja con Curves. Por cantidad de área modificada lidera ATLAS, pero esa métrica no mide fidelidad ni originalidad. [Lámina de cinco direcciones](../outputs/reference_studio/10E.4.1/comparisons/five-directions.png).

## Referencias sintéticas con colores fijos

Ocho fuentes de 160 × 160 mantienen los mismos cinco RGB y recuentos exactos. El contexto cromático se fijó además a la paleta, roles y features de Grid para aislar el efecto espacial del remuestreo y K-means. Se mantuvieron independientes los hashes y descriptores de las ocho fuentes. Con ORBIT fijo, las versiones Palette Only fueron idénticas. Las versiones Composition de izquierda y derecha difirieron en 8,16 % de píxeles y sus sesgos laterales cambiaron de −0,274 a +0,267. Alta densidad frente al centro tuvo 8,28 % de diferencia. Horizontal frente a vertical dio 12,36 % y horizontal frente a diagonal 12,38 %. La diagonal sintética se clasificó con axialidad 1,000, frente a 0,998 de ambas tramas rectas. El resultado sí responde a estadísticas espaciales generales. Las formas y orientaciones del original no se traducen directamente a las del diseño. [Lámina de controles espaciales](../outputs/reference_studio/10E.4.1/comparisons/controlled-references.png).

## Flujo completo y cierre de 10E.4

Se generó el mismo Title desde el motor directo, Uvicorn local y widgets reales de Streamlit vía AppTest, con SYNAPSE, Flexible, Composition, influencia 75, semilla 713, variación activada y tres textos personalizados. El cliente envió exactamente las opciones esperadas y el mismo SHA-256 de la fuente. Los tres caminos produjeron bytes idénticos. Cambiar influencia o nivel invalidó el resultado sin regeneración automática. Palette Only envió influencia efectiva cero. En la regresión, Flexible recuperó una paleta insuficiente mediante un auxiliar, y las dos sesiones de Streamlit se mantuvieron aisladas. [Paridad e invalidación](../outputs/reference_studio/10E.4.1/metrics/e2e.json).

El propietario confirmó 184 aprobadas, una advertencia Starlette, 50,70 s y salida 0, además de AUTO ORBIT, 9,69:1 y 240 ms observados en Studio. La regresión de auditoría registró 184 aprobadas, una advertencia Starlette, 51,89 s y salida 0. La modificación histórica de `test_art_directions.py` amplía la lista pública de tres a cinco temas; los chequeos del alias histórico y el default se conservan. El cierre local de 10E.4 registra 26 respuestas equivalentes, 40 huellas iguales, concurrencia 503 y timeout, aislamiento y ocho descargas comprobadas en Chrome. Se conservan las mediciones Windows de 407,80 MiB de pico FastAPI y 136,42 MiB de pico Streamlit, con 16,813 s y 0,016 s de CPU adicional respectivamente en el tramo HTTP medido. La instancia Render, el arranque en frío y varias sesiones cloud quedan pendientes de validación. El Uvicorn que se inició para esta auditoría se detuvo. [Regresión registrada](../outputs/reference_studio/10E.4.1/metrics/pytest.txt) · [Cierre técnico de 10E.4](REFERENCE_STUDIO_VALIDATION.md#10e4--fastapi-y-streamlit).

## Propuesta técnica priorizada

1. **Corregir el marco de coordenadas del fondo.** Definir elementos ORBIT y ATLAS respecto al lienzo efectivo, y anclar o recortar deliberadamente los horizontes en lugar de introducir bordes interiores. Verificar la figura visible en el rango de influencias y preservar las salidas históricas de Palette Only.
2. **Separar Style de Composition con cambios que se puedan atribuir.** Mantener en Style escala de motivos, ritmos y espaciado. En Composition, usar foco, regiones libres y masas para elegir entre anclajes o distribuciones predefinidas por tema. Auditar cajas de texto y de controles, recorte de motivos, contraste y colisiones. Empezar por Title ORBIT y HUD SYNAPSE y ELYSIUM.
3. **Mejorar señales espaciales y AUTO.** Medir orientación con signo y rectas dominantes, regularidad de repetición y distribución de masas. Verificar la diagonal, las rotaciones y el contraste local con las sintéticas de esta auditoría. Evaluar ORBIT frente a SYNAPSE con ejemplos revisados por diseñadores antes de cambiar pesos.
4. **Añadir comparación de salida en Studio.** Exponer diferencias efectivas por control, con comparaciones bajo demanda y una etiqueta clara para parámetros cuyo efecto se redondea o se limita al póster. Verificar valor de diseño con revisión del propietario.

### Reproducción y evidencias

```powershell
.\.venv\Scripts\python.exe -m scripts.audit_reference_adaptation
$base = Join-Path $env:TEMP ('pf-10e41-final-' + [guid]::NewGuid().ToString('N'))
.\.venv\Scripts\python.exe -m pytest tests/ -q -p no:cacheprovider --basetemp "$base" --tb=short
```

[Grid Title](../outputs/reference_studio/10E.4.1/comparisons/grid-title.png) · [Curves Title](../outputs/reference_studio/10E.4.1/comparisons/curves-title.png) · [HUD](../outputs/reference_studio/10E.4.1/comparisons/hud.png) · [Influencia](../outputs/reference_studio/10E.4.1/comparisons/influence.png) · [Cinco temas](../outputs/reference_studio/10E.4.1/comparisons/five-directions.png) · [Mapas](../outputs/reference_studio/10E.4.1/comparisons/difference-overview.png).
