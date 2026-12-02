# Preparación de publicación · 10E.6

**NO-GO para ofrecer Reference Studio públicamente.** La candidata está preparada para evaluación bajo límites representativos. Windows demostró menor memoria y recuperación tras saturación. La cuenta Render y el rendimiento bajo Linux de 0,1 CPU y 512 MB no se han verificado. Una demostración académica de acceso acotado puede ser viable con los servicios existentes si supera esas verificaciones.

## Matriz de decisión

| Criterio | Estado | Evidencia o condición |
| --- | --- | --- |
| Compatibilidad funcional | GO local | Regresiones Python y frontend y comparación de artefactos y respuestas. |
| Seguridad de cargas | GO local | Límites antes de decodificar, parser acotado en memoria y lectura con plazo. |
| Concurrencia y frecuencia | GO local | Una operación costosa admitida, 503 sin cola, 429 por presupuesto y recuperación al reponerse. |
| Aislamiento y privacidad | GO local | Estado por sesión, invalidez al reemplazar o eliminar, consentimiento y salidas sin almacenamiento intencional. Confirmar retención del proveedor. |
| Dependencias | GO local | npm y OSV sobre las versiones evaluadas sin avisos devueltos. Repetir sobre el entorno Linux que se publique. |
| Recursos, latencia y arranque en frío | Pendiente | Medir cgroup y CPU con la instancia prevista. Exigir pico de hasta 75 % de memoria, sin OOM ni reinicios, y verificar el tiempo real de la primera acción. |
| Configuración cloud y abuso | Pendiente | Confirmar límites de cuerpo, tiempo y conexiones en el borde. Considerar competencia de catálogo y sesiones nuevas. Confirmar cuota y alertas de egreso. |
| Rollback | Preparado | El propietario debe registrar los despliegues anteriores e identificar los selectores de rollback de cada panel. |

[Matriz y resultados en JSON](../outputs/reference_studio/10E.6/release-decision.json)

## Ajustes candidatos

| Plataforma | Variable o ajuste | Valor candidato |
| --- | --- | --- |
| Render | Runtime, build y proceso | Python 3.12.10 por equivalencia local, `python -m pip install -r requirements-api.txt`, raíz del repositorio, un worker. Confirmar instalación Linux y versión real de scikit-learn de los modelos. |
| Render | `PALETTEFORGE_CLOUD_MODE` | `true`. La variable de plataforma `RENDER=true` también activa la protección. |
| Render y Streamlit | `PALETTEFORGE_REFERENCE_TOKEN` | Secreto compartido de 32–128 caracteres de `A–Z a–z 0–9 _ -`. Usar el mismo valor en ambos servidores y guardarlo exclusivamente en sus paneles de secretos. |
| Render | `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` | `1` para cada variable. |
| Streamlit | Entrypoint, interpreter y origen | `studio/app.py`, Python validado por el propietario, `PALETTEFORGE_API_URL=https://paletteforge-api.onrender.com`. |
| Streamlit | `PALETTEFORGE_CLOUD_MODE` | `true`. Bloquea el destino en HTTPS y aplica el límite por sesión. |
| Vercel | `NEXT_PUBLIC_REFERENCE_STUDIO_ENABLED` | `false` durante preparación, despliegue de comprobación y rollback. Activar solo tras la aprobación y las comprobaciones de los servicios. |
| Vercel | URLs públicas | Conservar `NEXT_PUBLIC_SITE_URL`, `NEXT_PUBLIC_STUDIO_URL`, `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SWAGGER_URL` y `NEXT_PUBLIC_GITHUB_URL` con los valores documentados. |

Comando candidato de Render. La plataforma proporciona `PORT`; no usar este enlace de red para pruebas locales.

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port "${PORT}" --workers 1 \
  --no-proxy-headers --no-access-log --timeout-keep-alive 5 --limit-concurrency 16
```

Usar `/v1/artworks` como comprobación de salud. La disponibilidad confirma que se cargaron repositorio y modelos. El valor 16 limita conexiones/tareas en Uvicorn y se debe verificar en Linux. Sus rechazos pueden ser 503 del servidor antes del sobre JSON de la aplicación. El cupo de aplicación permite un solo cálculo. La identidad de cliente se gestiona fuera de la aplicación; el presupuesto no usa `X-Forwarded-For` ni supone que la IP de Streamlit represente a una sesión.

Configuración ilustrativa de Streamlit Community Cloud. Usar los valores del panel y un secreto generado por el operador. Las claves TOML de primer nivel se exponen como variables de entorno al proceso de la app. [Secretos de Streamlit](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)

```toml
PALETTEFORGE_CLOUD_MODE = "true"
PALETTEFORGE_API_URL = "https://paletteforge-api.onrender.com"
PALETTEFORGE_REFERENCE_TOKEN = "<SECRETO_COMPARTIDO_DEL_PANEL>"
```

Tratar el token como credencial exclusiva de servidor. Mantenerlo fuera de Git, de variables `NEXT_PUBLIC_*`, de JavaScript, del navegador, de logs y de evidencias. Si se rota, coordinar ambos servicios y repetir el smoke autenticado.

## Valores por confirmar en los paneles

- **Render.** Plan de cómputo y de workspace, región, memoria efectiva en bytes, CPU, cantidad de instancias y workers, intérprete, build y start command, nombre de rama y SHA, `PORT`, estado de autodespliegue, comprobación de salud, cuotas y consumo de egreso y horas, límites de proxy, observabilidad y retención. Confirmar que TLS termina en el borde y que la credencial se configuró sin revelar su valor.
- **Streamlit.** App y rama activas, entrypoint, versión Python, límites y memoria observada, secreto presente y origen fijo correcto, retención, reinicio y vía de recuperación del código anterior. Verificar que la app solo use el origen HTTPS y que dos sesiones mantengan aislamiento.
- **Vercel.** Proyecto, rama, raíz `web`, versión Node, comandos y variables públicas por entorno. Registrar el ID del despliegue estable y verificar que el flag de referencia siga en falso.

## Orden para un futuro despliegue autorizado

1. Registrar los tres despliegues estables y la configuración. Validar la candidata bajo Linux, incluidos arranque frío, A4 con original de tamaño máximo, scopes de autenticación, 429/503 y recuperación. Repetir evaluación de dependencias sobre el entorno instalado.
2. Con el CTA en falso y tras decisión GO, aplicar los ajustes de Render. Hacer un smoke acotado de catálogo, Swagger y referencias, con una referencia sintética. Confirmar 401 sin secreto, comportamiento autorizado e indicadores de memoria y errores. Verificar las políticas de abuso y retención.
3. Actualizar Streamlit con destino HTTPS, modo cloud y secreto correspondiente. Comprobar dos sesiones y el recorrido de referencia, incluido un arranque tras reposo real. Verificar que los flujos de catálogo siguen funcionando durante saturación.
4. Publicar la portada con el CTA inactivo. Validar las cinco colecciones, descargas, metadatos y comparación. Activar el CTA y recompilar únicamente con la autorización del propietario y los dos servicios funcionando.

Si el entorno Free resulta insuficiente, mantener las referencias fuera del acceso público y optar por una demostración local o con acceso acotado. Los resultados locales permiten seguir evaluando con el alojamiento existente. [Informe de capacidad](CLOUD_PERFORMANCE_REPORT.md) · [Rollback](RELEASE_ROLLBACK_PLAN.md)
