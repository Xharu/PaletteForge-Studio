# Capacidad y rendimiento cloud · 10E.6

## Configuración conocida

El repositorio identifica FastAPI en Render, Creative Studio en Streamlit Community Cloud y la portada en Vercel Hobby con raíz `web`. La cuenta y los paneles cloud no se consultaron. Para **una instancia Free de referencia**, Render documenta 0,1 CPU, 512 MB de RAM y una sola instancia. El servicio duerme tras 15 min sin tráfico y el despertar se describe como de alrededor de un minuto. El disco local es efímero y el workspace comparte 750 horas Free por mes. El egreso depende del plan del workspace y Hobby incluye 5 GB mensuales. El dueño debe comprobar plan, consumo y límites efectivos de su propia cuenta. [Cómputo](https://render.com/docs/compute-plans) · [Instancias Free](https://render.com/docs/free) · [Egreso](https://render.com/docs/outbound-bandwidth)

Python, comando y workers actuales de Render no están fijados por un manifiesto del repositorio. La configuración candidata fija un solo worker, reproduce Python 3.12.10 y necesita verificar wheels Linux y versiones instaladas. Render pide enlazar al puerto de la variable `PORT` sobre `0.0.0.0`. No se encontró en la documentación consultada una garantía aplicable de límite de cuerpo o tiempo en el borde de esta cuenta. [Servicios web](https://render.com/docs/web-services) · [Selección de Python](https://render.com/docs/python-version) · [Diagnóstico de despliegues](https://render.com/docs/troubleshooting-deploys)

## Entorno y mediciones

Windows, Python 3.12.10, un worker Uvicorn loopback y un hilo por biblioteca numérica configurada. Se registró memoria disponible del host antes del arranque y se muestreó RSS del worker cada 5 ms. El límite de parada se fijó en 480 MiB y no se alcanzó. También se obtuvo el pico de conjunto de trabajo de Windows. Docker y Podman no estaban disponibles y WSL no estaba instalado. No hubo medición cgroup ni CPU restringida al perfil Free.

Cada worker carga una vez los dos modelos de servicio con scikit-learn 1.9.1. El `RandomForestRegressor` conservó `n_jobs=8` en el artefacto inspeccionado. Las variables de BLAS, OMP y MKL no cambian ese valor. Medir la inferencia con la cuota Linux antes de decidir si limitar también ese paralelismo.

| Medida | Base Windows | Candidata Windows |
| --- | ---: | ---: |
| Importación | 2 848,18 ms | 2 998,02 ms |
| Datos | 53,46 ms | 56,92 ms |
| Modelos | 103,35 ms | 103,93 ms |
| Arranque a primera respuesta | 3 456,3 ms | 3 512,0 ms |
| RSS con modelos / reposo | 195,99 / 196,82 MiB | 195,84 / 196,55 MiB |
| RSS máxima muestreada | 408,49 MiB | 317,63 MiB |
| Pico de conjunto de trabajo del SO | 408,81 MiB | 318,39 MiB |
| RSS tras la serie | 210,86 MiB | 212,14 MiB |

Las cifras anteriores a 10E.6 incluyeron un pico de 409,57 MiB. La comparación de esta fase usa imágenes y método iguales para las operaciones comparables. La candidata añadió oleadas de simultaneidad después de la serie secuencial. El CPU acumulado de la candidata pasó de 2,5625 a 8,8594 s e incluye las operaciones adicionales. El dato describe el proceso Python, no el contenedor ni el consumo de Streamlit.

| Operación candidata | Pared | Pico RSS muestreado |
| --- | ---: | ---: |
| Análisis Grid | 58,67 ms | 212,14 MiB |
| Title Screen | 102,02 ms | 228,81 MiB |
| HUD | 94,90 ms | 216,56 MiB |
| Inventory Card | 84,69 ms | 210,34 MiB |
| Component Atlas | 86,49 ms | 212,79 MiB |
| Póster | 83,87 ms | 217,03 MiB |
| A4 | 173,33 ms | 243,91 MiB |
| ZIP | 170,05 ms | 218,89 MiB |
| Predicción | 154,98 ms | 212,23 MiB |
| Análisis JPEG de 9 992 447 bytes | 467,5 ms | 266,3 MiB |
| Análisis PNG de 12 MP | 229,3 ms | 257,8 MiB |
| A4 PNG de 12 MP con consentimiento | 788,6 ms | 317,63 MiB |

Grid 3157 bytes se midió con tres muestras por ruta. Pared indica mediana y RSS el máximo de las tres. JPEG y PNG grandes se midieron una vez por operación. El A4 con original bajó de 408,49 a 317,63 MiB de pico, unos 90,86 MiB. La decodificación conserva el ráster RGB/RGBA ya cargado cuando no necesita conversión de perfil o transparencia. La placa del póster reduce en el modo existente antes de componer y evita convertir el ráster completo a RGBA. Las pruebas compararon píxeles con el montaje anterior, incluyendo transparencia. La mejora demostrada corresponde a memoria. Los tiempos individuales de imágenes grandes variaron y no se atribuyen exclusivamente al cambio.

La candidata tuvo 42 solicitudes de referencia, 34 éxitos, seis 503, un 401 y un 415 previstos. Con 2, 3 y 4 A4 simultáneos, pasó exactamente uno en cada oleada y se rechazó el resto con `Retry-After: 3`. La operación siguiente respondió 200. En una instancia local con el modo cloud activo, seis A4 agotaron el presupuesto inicial, el siguiente devolvió 429 con 7 s de espera y el reintento posterior respondió 200. [Base](../outputs/reference_studio/10E.6/baseline-windows.json) · [Candidata](../outputs/reference_studio/10E.6/candidate-windows.json) · [Presupuesto activo](../outputs/reference_studio/10E.6/cloud-budget-windows.json)

## Validación Linux que falta

Confirmar el límite real y exigir como criterio de publicación un pico cgroup de **hasta 75 % del límite medido**, sin OOM ni reinicios. El margen del 25 % cubre variación de decodificadores, asignaciones del servidor, memoria nativa y picos breves que RSS puede omitir. Con 512 MB decimales el criterio provisional equivale a 384 MB, cerca de 366 MiB. El dato Windows no sustituye esa medición.

En un equipo Linux ya autorizado, usar un checkout de la candidata y un contenedor con un único worker. El ejemplo usa un límite provisional en bytes explícitos, que debe ajustarse al valor real. La imagen de pruebas se construye antes de aplicar el límite. Cada ejecución crea un cgroup nuevo con red desactivada y usa solo loopback interno.

```bash
mkdir -p outputs/reference_studio/10E.6/linux
pf_build_context=$(mktemp -d)
cp requirements-api.txt "$pf_build_context/"
cat > "$pf_build_context/Dockerfile" <<'DOCKERFILE'
FROM python:3.12.10-slim
COPY requirements-api.txt /tmp/requirements-api.txt
RUN python -m pip install --no-cache-dir -r /tmp/requirements-api.txt psutil==7.2.2
DOCKERFILE
docker build -t paletteforge-10e6-local "$pf_build_context"
for pf_profile in candidate cloud-budget; do
  docker run --rm --network none --cpus=0.1 --memory=512000000 --memory-swap=512000000 \
    --mount "type=bind,src=$PWD,dst=/workspace,readonly" \
    --mount "type=bind,src=$PWD/outputs/reference_studio/10E.6/linux,dst=/evidence" \
    -e PYTHONDONTWRITEBYTECODE=1 -w /workspace paletteforge-10e6-local sh -ec '
      python -m scripts.measure_cloud_candidate --profile "$1" --rss-stop-mib 366 --output "/evidence/$1.json"
      cat /sys/fs/cgroup/memory.max /sys/fs/cgroup/memory.peak /sys/fs/cgroup/memory.events \
        /sys/fs/cgroup/cpu.max /sys/fs/cgroup/cpu.stat
    ' sh "$pf_profile"
done
```

Para aislar el pico de servicio del generador de fixtures, ejecutar además las operaciones con el cliente fuera del cgroup del servidor, sobre una red privada de pruebas sin publicar puertos. Registrar primero el arranque limpio y luego una serie fría y otra caliente de análisis y A4 con PNG, JPEG y WebP cerca de ambos límites, incluidos alfa, ICC y EXIF. Bajo CPU limitada se pueden reponer unidades mientras se procesa un A4. Si eso evita el 429 del perfil cloud, repetir el rechazo con una serie de análisis pequeños que pueda agotar el presupuesto. Verificar OOM, ancho de banda, CPU efectivo, tiempos de borde, estado tras desconexión y recuperación, y memoria de Streamlit con dos sesiones. Las mediciones del contenedor completo deben incluir el proceso real de servicio y considerar la huella del driver cuando comparten cgroup. [Matriz de publicación](RELEASE_READINESS.md)
