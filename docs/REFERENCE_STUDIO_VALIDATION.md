# Validación de Reference Studio

## 10E.0 y 10E.1

Base `b2b9b84` en Windows con Python 3.12.10 y Pillow 13.0.0. Pillow confirmó compatibilidad con JPEG, WebP y LittleCMS.

| Comprobación | Antes | Después |
| --- | --- | --- |
| Pytest completo | 73 aprobadas | 103 aprobadas, incluidas 30 nuevas |
| `npm.cmd test` en `web/` | 9 aprobadas | 9 aprobadas |

El primer intento de pytest encontró permisos insuficientes en el directorio temporal predeterminado de Windows. La base y la regresión se ejecutaron con directorios temporales únicos y la caché de pytest desactivada. Se conservó el aviso preexistente de deprecación de TestClient. Node mantuvo su aviso de detección del formato de módulo.

```powershell
$pfTmp = Join-Path $env:TEMP ('pf-10e-' + [guid]::NewGuid().ToString('N'))
.venv/Scripts/python.exe -m pytest tests/ -q --tb=short -p no:cacheprovider --basetemp $pfTmp

cd web
npm.cmd test
```

Las pruebas nuevas cubren los tres formatos, WebP sin pérdida, animaciones, transparencia, orientación, metadatos, ICC, niveles de gris de 16 bits, límites de tamaño, archivos malformados, muestras estrechas y repetición de llamadas sin archivos ni estado compartido. Comparan las 38 características con las de inferencia para el mismo payload, el muestreo RGB con la extracción del catálogo y los pares AA/AAA con el cálculo original.

## CPU y memoria observadas

Se analizó un PNG RGBA sintético por tamaño en procesos de Python nuevos. El tiempo se midió alrededor de `analyze_reference` después de importar dependencias y leer los bytes. La memoria máxima es el conjunto de trabajo del proceso entero en Windows.

| PNG RGBA | Bytes codificados | Tiempo de pared | Tiempo de CPU | Memoria máxima |
| --- | ---: | ---: | ---: | ---: |
| 160 × 96 | 384 | 0,106 s | 0,234 s | 168,2 MiB |
| 4000 × 3000 | 52 738 | 0,316 s | 1,031 s | 257,2 MiB |

Son mediciones puntuales con entradas sintéticas. La configuración de concurrencia y tiempos de espera requiere una prueba en el entorno de destino.

## Compatibilidad de despliegue

En 10E.1 `requirements-api.txt` fijaba Pillow, NumPy, SciPy y scikit-learn, y la comprobación de Linux fue estática porque WSL carecía de una instalación disponible. En 10E.4 ese manifiesto incluye el parser multipart. Quedan por verificar los códecs y la capacidad de la instancia Linux del proveedor.

## 10E.2 — Cinco direcciones

- Antes, 103 pruebas aprobadas en 18,17 s. Después, **110 aprobadas en 27,16 s**, incluidas siete nuevas. Se mantuvo la advertencia de Starlette sobre TestClient.
- Se compararon 24 huellas SHA-256 de pantallas, pósteres, PNG de kits y ZIP de NOCTURNE, ATLAS y ORBIT con los mismos renders del commit `69ace07` en el mismo entorno. Las 24 coincidieron.
- Strict dio un mínimo de texto de **6,4885:1** para SYNAPSE y **7,2938:1** para ELYSIUM en Title, HUD y kit. Los pósteres alcanzaron mínimos de **15,9323:1** y **13,1404:1** con sus fondos editoriales. El validador comprobó el respaldo del glifo y su preservación al terminar cada nuevo render.
- Para Flexible se usó CMA 122351, con máximo interno de **4,3832:1**. Strict lo rechazó. Flexible registró `#FFFFFF` auxiliar para texto y obtuvo un mínimo de **4,9907:1** en ambos temas. Las superficies y ornamentos usaron colores de la paleta.
- El inventario PNG confirmó 1920 × 1080 en Title, HUD y carga, 512 × 768 en carta, 1024 × 1024 en atlas, 1240 × 1754 en póster y 2480 × 3508 en A4. Pillow leyó 299,9994 DPI en ambas impresiones. Las cartas y atlas conservaron RGBA con alfa binario y los ZIP pasaron verificación de integridad y reproducibilidad.
- Los diez originales de comparación conservaron CMA 141168, Strict y 1920 × 1080. Al comparar las parejas de imágenes reducidas a 192 × 108, la fracción mínima de píxeles distintos fue 53,05 % en Title y 28,18 % en HUD. Es una comprobación del render, con revisión perceptual pendiente.

```powershell
.venv/Scripts/python.exe -m scripts.generate_art_directions
$p = Join-Path $env:TEMP ('pf-10e2-full-' + [guid]::NewGuid())
.venv/Scripts/python.exe -m pytest tests/ -q -p no:cacheprovider --basetemp $p --tb=short
```

La guía enumera la evidencia que debe revisar el propietario. Los 33 archivos generados están bajo `outputs/reference_studio/10E.2/`. La revisión se limita al motor local y sus salidas de Windows. [Guía de arte y vínculos a la evidencia](ART_DIRECTION_GUIDE.md).

## 10E.3 — Generación guiada

- Base `8175ee5` con 110 pruebas aprobadas en 27,08 s. La suite posterior pasó **151 pruebas en 34,59 s**, incluidas 41 nuevas. Se conserva el aviso de Starlette sobre TestClient.
- Coincidieron 40 huellas SHA-256 contra los renderizadores de la base, incluidas las 24 históricas de NOCTURNE, ATLAS y ORBIT y 16 de SYNAPSE y ELYSIUM. Se compararon píxeles de Title, HUD y pósteres, y bytes de los PNG de kit y ZIP.
- Las pruebas verificaron cambios en píxeles para los cinco Title Screens a influencia 0, 50 y 100 con texto y paleta constantes. También verificaron cambios geométricos en HUD, carta, carga, atlas y ambas medidas de póster. Se comprobó la reproducción del ZIP por semilla y los cambios de píxeles entre semillas distintas.
- La muestra Strict de SYNAPSE obtuvo un mínimo de **5,4155:1**. El A4 de ELYSIUM obtuvo **14,4882:1**. La prueba Flexible con CMA 122351 registró blanco auxiliar y comprobó que desaparece por completo al omitir la pasada de texto.
- AUTO ordenó primero ORBIT para Grid (0,723) y ELYSIUM para Curves (0,804). Las puntuaciones son afinidades heurísticas. Grid tuvo densidad de bordes 0,1693 y Curves 0,0286. Para Curves, la escala efectiva del motivo fue 1,0000; 0,8825 y 0,7651 a influencia 0, 50 y 100.

### Medición local

Windows, Python 3.12.10. Una ejecución del generador utilizó Grid y Curves, ambas sintéticas. Las duraciones de generación incluyen la codificación. El pico de conjunto de trabajo de **213,68 MiB** corresponde al proceso completo. En una medición previa del mismo flujo, la comprobación de píxeles con tuplas llegó a 838,63 MiB. Se sustituyó en el flujo guiado por un conteo acotado de colores en Pillow.

| Operación | Tiempo de pared | Bytes de entrada o exportación |
| --- | ---: | ---: |
| Analizar Grid | 0,108 s | 3 157 |
| Analizar Curves | 0,055 s | 3 451 |
| Title | 0,140 s | 24 497 |
| HUD | 0,041 s | 16 655 |
| Carta | 0,019 s | 10 897 |
| Carga | 0,046 s | 21 398 |
| Atlas | 0,029 s | 15 250 |
| Póster | 0,067 s | 24 470 |
| A4 | 0,192 s | 62 620 |
| Kit ZIP | 0,101 s | 39 469 |

Falta medir en Linux con los modelos cargados, los cuerpos multipart, imágenes de tamaño máximo y solicitudes concurrentes. El A4 de 8,7 millones de píxeles y el proceso previo de decodificación pueden elevar el pico en Render. Streamlit deberá acotar el tamaño de la sesión y la cantidad de descargas generadas.

```powershell
.venv/Scripts/python.exe -m scripts.generate_guided_evidence
$p = Join-Path $env:TEMP ('pf-10e3-full-'+[guid]::NewGuid())
.venv/Scripts/python.exe -m pytest tests/ -q -p no:cacheprovider --basetemp $p --tb=short
```

Los 18 archivos de evidencia se guardaron en `outputs/reference_studio/10E.3/`. [Comparativas, kit y A4](REFERENCE_GUIDED_GENERATION.md#evidencias).

## 10E.4 — FastAPI y Streamlit

### Recorrido en navegador local

Chrome headless 158.0.8127.37 vía CDP, Streamlit 1.67.0 y FastAPI en loopback. Se abrió Art Gallery, se subió Grid en Reference Studio y se confirmó que la vista previa precede al análisis. El recorrido comprobó paleta y recomendación, elección de SYNAPSE y nivel de composición, influencia 100, Title Screen, HUD, activación global, Palette Inspector, Game Themes, Game Asset Kit, Prediction Lab y Print Studio. Después se eliminó la referencia, se seleccionó CMA 141168 y se abrió su Palette Inspector. Chrome efectivamente descargó los ocho archivos indicados en el registro, con sus tamaños y firmas iniciales. [Registro de Chrome](../outputs/reference_studio/10E.4/validation/chrome-e2e.json).

AppTest complementa el navegador con cambio de modo y dirección en ambas ubicaciones, actualización de configuración, reemplazo, aislamiento de dos sesiones, reintento tras un timeout, bloqueo de envíos privados a otro origen y consentimiento del póster. Para reproducir el recorrido, inicia ambos servicios como indica la guía. Usa `grid.png` y después `curves.png`. Comprueba que una segunda sesión empiece sin referencia y que al volver a Strict o cambiar la influencia desaparezca la descarga generada con los parámetros anteriores. La revisión manual del propietario, el arrastre interactivo, el lector de pantalla y la inspección visual en dispositivos estrechos quedan pendientes. [Guía local](REFERENCE_STUDIO_USER_GUIDE.md).

### Medición HTTP local

Windows, Python 3.12.10, un proceso FastAPI con modelos cargados y un proceso Streamlit. Medianas de tres solicitudes consecutivas por ruta con la referencia sintética Grid de 3157 bytes. La medición comenzó después del recorrido de navegador. Tiempo de pared con `perf_counter` y contadores de proceso con `psutil`. [Registro de recursos](../outputs/reference_studio/10E.4/validation/http-resources.json).

| Operación | Pared en loopback |
| --- | ---: |
| Análisis Grid | 55,73 ms |
| Title Screen | 108,97 ms |
| HUD | 89,19 ms |
| Kit ZIP | 165,89 ms |
| A4 | 222,99 ms |
| Predicción | 92,29 ms |
| Análisis de Grid a 4000 × 3000, una solicitud | 147,71 ms |
| A4 con esa referencia y consentimiento, una solicitud | 620,15 ms |

FastAPI sumó 16,813 s de CPU de usuario y sistema durante la medición HTTP. Su RSS pasó de 209,06 a 207,95 MiB y el pico histórico del proceso subió de 248,93 a 407,80 MiB. Streamlit mantuvo RSS de 132,71 MiB y pico histórico de 136,42 MiB, con 0,016 s de CPU adicional mientras las solicitudes iban directamente a FastAPI. El pico de Streamlit incluye el recorrido de navegador anterior. Quedan por medir consumo con varias sesiones concurrentes de Streamlit, margen de memoria de la instancia desplegada y arranque en frío en Linux. [Controles y riesgos cloud](REFERENCE_STUDIO_SECURITY.md#validación-pendiente-antes-de-publicar).

### Regresión, compatibilidad y seguridad

```powershell
$base = Join-Path $env:TEMP ('paletteforge-10e4-final-' + [guid]::NewGuid().ToString('N'))
.\.venv\Scripts\python.exe -m pytest tests/ -q --basetemp "$base" -p no:cacheprovider --tb=short
```

184 aprobadas, 0 fallos, 1 advertencia en 82,88 s, salida 0. Incluye las 151 pruebas previas y 33 casos nuevos. La única advertencia de Pytest viene de Starlette por su uso de `httpx` en `TestClient`. En el recorrido local, Streamlit también avisó sobre `use_container_width` en vistas históricas. La prueba existente del enum público se amplió a las cinco direcciones aprobadas y conserva el chequeo de los tres valores históricos y el default.

Se comparó la copia de trabajo con `b86185c` usando el mismo entorno, fuentes y CMA 141168. Coincidieron las 40 huellas de los recursos Strict (cinco temas por ocho recursos) y 26 respuestas históricas por estado, tipo y SHA-256 del cuerpo. Se usaron píxeles para los cuatro renders principales y bytes para los PNG de kit y el ZIP. Las pruebas de API verificaron los dos temas añadidos y compararon cada ruta parametrizada con su default explícito. [Comparación histórica](../outputs/reference_studio/10E.4/validation/historical-compatibility.json).

Sobre Uvicorn local se verificaron límites de formulario y encabezados, compresión no admitida, reconstrucción controlada, verificación de hash y nombres fijos. Durante una carga multipart fragmentada, la segunda referencia recibió 503 con `Retry-After: 3`, el catálogo respondió 200 y la primera carga terminó. Dos referencias sucesivas conservaron hashes independientes. Una carga incompleta recibió `REFERENCE_UPLOAD_TIMEOUT` a los 19,997 s. La solicitud siguiente ocupó el cupo y respondió 200. [Registro de seguridad HTTP](../outputs/reference_studio/10E.4/validation/http-security.json).

FastAPI y Streamlit se detuvieron. Se verificó que terminaron los dos procesos y que no quedaron listeners en los puertos 8000 y 8501 ni en los puertos CDP de Chrome de prueba.

## Confirmación del propietario y auditoría 10E.4.1

El propietario confirmó FastAPI y Streamlit locales, carga y análisis, cinco direcciones en la interfaz y una regresión de 184 pruebas aprobadas con una advertencia de Starlette, 50,70 s y salida 0. Para Grid observó AUTO ORBIT, contraste máximo 9,69:1 y 240 ms mostrados por Studio. El tiempo mostrado corresponde a esa observación.

La auditoría registró 184 aprobadas en 51,89 s, una advertencia y salida 0. Verificó paridad byte a byte entre motor, Uvicorn local y AppTest y que cambiar nivel o influencia invalida el resultado. Contrastó 72 renders y diagnosticó el recorte en ORBIT y un alcance compositivo desigual. Estas pruebas completan la validación documental y técnica en local. Capacidad, retención y mitigación de abuso en Render siguen pendientes antes de exponer las rutas. [Auditoría y evidencias](REFERENCE_ADAPTATION_AUDIT.md).

## 10E.4.2 — Composición adaptativa

Se reprodujeron las 40 huellas de los cinco temas y las 26 respuestas del catálogo del registro 10E.4. Se comparó un Title ORBIT de influencia 75 con semilla 247 y texto personalizado en motor directo, Uvicorn loopback y Streamlit AppTest. Los tres produjeron los mismos bytes y los metadatos reflejaron la estrategia real. Tema, influencia y nivel invalidaron el resultado hasta la siguiente generación. La prueba de semilla detectó que la primera implementación de telemetría adaptativa del HUD no reflejaba variaciones. Se restauró la traslación acotada dentro del panel y esa prueba histórica se conservó. [Huellas](../outputs/reference_studio/10E.4.2/regression/historical.json) · [Paridad](../outputs/reference_studio/10E.4.2/metrics/e2e.json).

195 renders Strict en las matrices de evidencia conservaron los datos de paleta. El menor contraste de texto auditado fue 5,4155:1. Las pruebas también verificaron Flexible, alfa binario, dimensiones, DPI e integridad ZIP. Los 15 layouts se probaron en ambas clases de pantalla con perfiles controlados. Los perfiles de centro, izquierda y derecha seleccionaron núcleo central, telemetría reflejada y telemetría sin reflejar para ORBIT, con los colores de control fijos. La retícula periódica obtuvo modularidad 0,961 y la variante con fase irregular 0,584. Las diagonales de ambos signos se separaron de los bordes axiales. [Láminas y controles](ADAPTIVE_COMPOSITION_ENGINE.md#evidencia-y-límites).

| Referencia AUTO | A→B Title / HUD | B→C Title / HUD | Estrategia C |
| --- | ---: | ---: | --- |
| Grid · ORBIT de 0,7235 a 0,7372 | 7,56 % / 2,92 % | 15,41 % / 30,67 % | Telemetría lateral |
| Curves · ELYSIUM de 0,8040 a 0,6565 | 1,63 % / 0,98 % | 13,62 % / 20,69 % | Asimetría orgánica |

Las diferencias se expresan como píxeles modificados. En Grid, la nueva transformación Style elimina el recorte que inflaba parte del cambio anterior. Composition redistribuye instrumentos, estado y acciones del HUD. Curves coloca el motivo a la izquierda y los controles a la derecha conservando su identidad lunar. La ventaja AUTO de ELYSIUM frente a NOCTURNE en Curves es pequeña, 0,6565 frente a 0,6538. Los puntajes de versiones distintas usan pesos distintos. [Afinidades](../outputs/reference_studio/10E.4.2/metrics/auto-before-after.json) · [Diferencias](../outputs/reference_studio/10E.4.2/metrics/differences.json).

Medición Windows en un worker Uvicorn con modelos cargados. Las medianas usan tres solicitudes HTTP por ruta con Grid. El análisis local directo y el render usaron cinco muestras. El descriptor Sobel y de actividad se midió sobre la muestra preparada con diez ejecuciones. Los casos de 12 MP corresponden a una solicitud por operación.

| Operación | 10E.4 en Windows | 10E.4.2 en Windows |
| --- | ---: | ---: |
| Análisis HTTP Grid | 55,73 ms | 48,18 ms |
| Title HTTP | 108,97 ms | 119,98 ms |
| HUD HTTP | 89,19 ms | 99,75 ms |
| ZIP HTTP | 165,89 ms | 185,00 ms |
| A4 HTTP | 222,99 ms | 227,51 ms |
| Análisis HTTP 12 MP | 147,71 ms | 163,21 ms |
| A4 HTTP 12 MP con consentimiento | 620,15 ms | 588,15 ms |
| Pico del proceso FastAPI | 407,80 MiB | 409,57 MiB |

Las exportaciones cambiaron de contenido, estrategia y metadatos. Los números comparan muestras locales de rutas equivalentes y no aíslan la latencia de una única modificación. El descriptor directo tomó 2,31 ms, el análisis directo 39,45 ms y el Title directo 46,38 ms. El Title ocupó 28 499 bytes, el HUD 16 531, el ZIP 30 274 y el A4 49 254. FastAPI acumuló 16,906 s de CPU de usuario y sistema durante el tramo HTTP y terminó con 211,61 MiB de RSS. La ejecución AppTest compartió el proceso con el benchmark directo y alcanzó 234,94 MiB de pico acumulado. La comparación directa de memoria con un servidor Streamlit independiente queda pendiente. La capacidad del proveedor debe medirse en Linux con configuración y límites de instancia conocidos. [Muestras, pesos de exportación y memoria](../outputs/reference_studio/10E.4.2/metrics/resources.json).

Regresión final con un `--basetemp` único y `-p no:cacheprovider`. 206 aprobadas, 0 fallos, 1 advertencia heredada de Starlette, 61,45 s, salida 0. El servidor Uvicorn de prueba se detuvo y el puerto local quedó libre. [Registro de Pytest](../outputs/reference_studio/10E.4.2/regression/pytest.txt).

## 10E.5 — Exhibición web

El propietario aprobó las láminas de Grid, Curves, las quince estrategias, HUD y la corrección de ORBIT de 10E.4.2 antes de la integración web. El build local de 10E.5 prerenderizó la portada con Next.js 16.4.6 y Turbopack, con FastAPI y Streamlit fuera de ejecución.

| Comando desde `web/` | Resultado |
| --- | --- |
| `npm.cmd test` | 14 aprobadas, incluidas las nueve existentes. Salida 0. Node mantuvo su aviso heredado sobre el tipo de módulo. |
| `npm.cmd run lint` | Salida 0. |
| `npm.cmd run typecheck` | Salida 0. |
| `npm.cmd run build` | Salida 0. Portada, icono, robots y sitemap estáticos. |

Se cotejaron 18 archivos de las dos colecciones nuevas y ocho del comparador. Los 26 coinciden byte a byte con sus fuentes. Los A4 conservan 2480 × 3508 px y 299,9994 DPI y las cartas y atlas conservan RGBA con alfa de 0 a 255. Los dos ZIP mantienen sus miembros, manifiesto, créditos y CRC válidos. Chrome descargó un PNG RGBA, ZIP, A4 y póster cromático y los cotejó con sus originales servidos. Se comprobó la descarga de JSON de SYNAPSE con la proporción exacta. [Inventario y huellas](../outputs/reference_studio/10E.5/validation/asset-integrity.json)

Chrome headless 158.0.8127.91 verificó el Hero y el reflujo a 320, 390, 768, 1024, 1440 y 1920 px. Se seleccionaron los cinco capítulos en Chromatic Lab y Viewer, los cinco productos de SYNAPSE y ELYSIUM y los niveles A/B/C por teclado en Grid y Curves. Se comprobó copia de HEX, paleta y CSS, regreso de Flexible a Strict, restauración de foco tras Escape, navegación móvil y movimiento reducido. El radio seleccionado mostró foco de 2 px y altura de 44 px. Se comprobó la región viva del comparador. Axe-core 4.14.1 pasó las 21 reglas aplicables a la nueva sección en escritorio y móvil, con cero infracciones. La revisión con lector de pantalla queda pendiente. [Registro de Chrome](../outputs/reference_studio/10E.5/validation/chrome.json) · [Captura de Curves](../outputs/reference_studio/10E.5/validation/reference-curves-desktop.png) · [Captura móvil](../outputs/reference_studio/10E.5/validation/reference-mobile.png)

El build local con origen HTTPS sirvió canónica, Open Graph, favicon, robots y sitemap. Los enlaces externos comprobados carecían de destinos loopback. Con la opción de disponibilidad en falso, Next start sirvió el aviso de próxima disponibilidad. En Next dev con la opción en verdadero, el CTA apuntó al origen público de Creative Studio y mostró la indicación de navegación lateral. Se detuvieron los servidores locales. [Verificación del CTA](../outputs/reference_studio/10E.5/validation/cta.json)

En tres navegaciones por tamaño, sin caché HTTP del navegador, JavaScript comprimido sumó 152 604 bytes en siete archivos, frente a 150 447 en 10D.4. Las fuentes sumaron 648 320 bytes en ambas fases. LCP local de 204–224 ms a 1440 px y 116–220 ms a 390 px, con CLS máximo de 0,00633. Cada carga inicial transfirió 40 867 bytes de imágenes a 1440 px y 10 696 a 390 px. Ninguna solicitó las imágenes de la demostración. Las mediciones son de loopback, sin limitación de red ni CPU. Lighthouse y la medición de producción quedan pendientes. [Métricas y capturas](../outputs/reference_studio/10E.5/validation/)

## 10E.6 — Candidata cloud

Windows con Python 3.12.10, Node 26.14.0 y npm 11.21.3. Las pruebas HTTP usaron un solo worker en loopback. La fase se inició sobre la rama `feature/reference-guided-studio` en `81ddc08`.

| Comprobación | Resultado |
| --- | --- |
| Pytest completo | 217 aprobadas, incluidas 11 nuevas, en 58,78 s. Salida 0 y una advertencia heredada de Starlette. |
| `npm.cmd test`, lint, typecheck y build | 14 pruebas aprobadas. Los cuatro comandos salieron con código 0. La portada, el icono, robots y sitemap se prerenderizaron con el CTA de referencia en falso. |
| Compatibilidad histórica | Coincidieron 40 huellas de los cinco temas y 26 respuestas por estado, tipo y SHA-256 con el registro histórico. |
| Seguridad y recuperación | Credencial antes del cuerpo, 413 por límite JSON, 503 sin cola para operaciones costosas y 429 antes del multipart al agotar el presupuesto. El acceso volvió a responder tras liberar el cupo y reponerse el presupuesto. |
| Dependencias | `pip check` correcto. OSV devolvió cero avisos sobre 46 pares en Windows. `npm audit` devolvió cero vulnerabilidades del lockfile. |
| A4 con original de 12 MP | Pico RSS muestreado de 408,49 MiB en la base y 317,63 MiB en la candidata. Paridad de píxeles comprobada sobre dos montajes sintéticos, RGB y RGBA. |

```powershell
$base = Join-Path $env:TEMP ('paletteforge-10e6-' + [guid]::NewGuid().ToString('N'))
.\.venv\Scripts\python.exe -m pytest tests/ -q --basetemp "$base" -p no:cacheprovider --tb=short
```

La serie candidata registró 42 solicitudes, con 34 respuestas 200, seis 503, una 401 y una 415 previstas. Las oleadas de 2, 3 y 4 A4 admitieron exactamente una operación cada una. Con el presupuesto cloud activo, seis A4 agotaron el saldo inicial y el siguiente recibió 429. El reintento tras los 7 s indicados respondió 200. Los procesos de prueba se cerraron. El puerto loopback quedó libre. [Regresiones y mediciones](../outputs/reference_studio/10E.6/) · [Auditoría de seguridad](CLOUD_SECURITY_AUDIT.md)

Docker no estaba disponible y WSL no estaba instalado. La candidata queda pendiente de medir en Linux con los límites reales de la cuenta, incluida la retención de borde y el arranque en frío. La decisión de publicación es NO-GO hasta completar estas comprobaciones y obtener la autorización del propietario. [Capacidad](CLOUD_PERFORMANCE_REPORT.md) · [Matriz de publicación](RELEASE_READINESS.md)
