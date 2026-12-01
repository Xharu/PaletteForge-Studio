# Palette Forge Studio — workspace rules
- Fuente de verdad: REQUIREMENTS.md (docente), luego ARCHITECTURE.md y DATA_CONTRACTS.md. No cambiar contratos sin justificar y registrar el cambio.
- Ejecuta solo la fase/prompt solicitado; lee PROGRESS.md y únicamente las secciones y archivos pertinentes. No recorras todo el repositorio, ni cargues imágenes, joblib, CSV completos, notebooks con salidas extensas o logs completos al contexto. Usa cabeceras, muestras y resúmenes.
- Un agente por sesión. No delegar ni investigar en web por defecto. No reescribir módulos sanos. No añadir frameworks ni servicios sin aprobación.
- Python >=3.10, semilla 42, K-means k=5, CC0 por registro, máximo 6 descargas concurrentes, caché, seis modelos y CV 5 folds; API FastAPI + Pydantic, Pillow, pytest. No inventar datos, métricas, capturas, horas ni resultados.
- Pantallas y assets: solo cinco colores de la obra; texto >=4.5:1. La interfaz Studio puede usar sus propios tokens. Si no es factible el contraste estricto, informar y no falsificar.
- Sin credenciales, sin evadir controles anti-bot, sin desactivar TLS, sin acciones destructivas ni cambios fuera del workspace sin permiso. No abrir puertos públicos.
- Usar .venv, paths relativos a raíz, typing, funciones pequeñas, dependencias mínimas y errores explícitos. Notebooks llaman a código reutilizable; no duplicar algoritmos.
- Ejecutar pruebas acotadas, no descargar o entrenar si no corresponde. Si dos intentos de corrección fallan, detenerse y resumir el bloqueo.
- Al cerrar: actualizar solo las casillas verificadas de TASKS.md, PROGRESS.md (máx. ~60 líneas), y añadir entrada breve en docs/DECISIONS.md si cambió un contrato. Resumir archivos, comando, resultado real, bloqueo y próximo prompt. No empezar otra fase.
