# Reference-Guided Creative Studio

La base estable es `b2b9b84` en `main`, alineada con `origin/main` y con el cierre 10D.5 registrado. El desarrollo local se realiza en `feature/reference-guided-studio`.

## Primera ejecución

1. **10E.0.** Revisar la base, los contratos y las dependencias. Ejecutar la regresión de referencia antes de cambiar código.
2. **10E.1.** Añadir un analizador en memoria de PNG, JPEG y WebP. Validar antes de decodificar y preparar muestras acotadas. Reutilizar la extracción cromática, el contraste y las 38 características del catálogo. Añadir descriptores visuales heurísticos y probar entradas válidas, límites, errores, transparencia y reproducibilidad.
3. Ejecutar la regresión posterior y documentar el resultado. Cerrar la ejecución antes de 10E.2.

## Arquitectura de partida

- `scripts/extract.py` llama a `app/palette.py` para la extracción del catálogo. `app/models_service.py` usa el mismo contrato de características con los modelos locales cargados por FastAPI.
- `app/contrast.py` calcula luminancia y contraste. `app/render.py`, `app/assets.py` y `app/print_poster.py` generan los productos. Las rutas de `app/main.py` resuelven la obra CMA y reutilizan estos módulos.
- Streamlit consume FastAPI por HTTP. Next.js sirve su colección curada con datos y archivos propios de `web/`.
- Pillow, NumPy y scikit-learn ya están fijados en `requirements.txt`. La primera ejecución usa esas dependencias y los códecs de Pillow. Las pruebas de Windows y las comprobaciones de Linux se registran por separado.

## Hitos de la ampliación

| Hito | Criterio de salida |
| --- | --- |
| 10E.2 | Implementado localmente. SYNAPSE y ELYSIUM tienen conjuntos completos, obras CC0 del catálogo y comparación común. Pendiente aprobación visual. Véase [la guía de arte](ART_DIRECTION_GUIDE.md). |
| 10E.3 | Contexto de generación para CMA y referencia con efectos verificables de estilo, composición, influencia y semilla. |
| 10E.4 | FastAPI sin persistencia y módulo Reference Studio con aislamiento de sesión, integración en los módulos existentes y trazabilidad de exportaciones. |
| 10E.5 | Cinco colecciones curadas y CTA que conduce a Reference Studio mediante la navegación disponible. |
| 10E.6 | Regresión completa, validación visual y de seguridad, y evidencias separadas de los archivos originales. |
| 10E.7 | Validación de recursos en Linux, orden de publicación y procedimiento de rollback documentados. |

La fase 09 queda pendiente hasta terminar la validación de 10E.
