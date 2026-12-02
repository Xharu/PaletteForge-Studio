# Registro de decisiones técnicas (ADR ligero)
- ADR-001: monolito Python + Streamlit por HTTP; CSV/JSON/joblib. Motivo: alcance académico, reproducibilidad, menos dependencias.
- ADR-002: features calculadas desde paleta canonizada y estadísticas ponderadas. Motivo: contrato de inferencia idéntico a entrenamiento. No son estadísticas exactas de píxeles originales.
- ADR-003: CV sobre train, regla de selección antes de test, modelos persistidos ajustados a train. Motivo: evitar selección sobre holdout.
- ADR-004: colores estrictos en pantallas, error explícito si no hay contraste suficiente. Motivo: no inventar colores ni afirmar cumplimiento imposible; consultar al docente si exige render para todas las obras.
- ADR-005: kit + Streamlit + print; estética de herramienta profesional y reutilización de componentes. Decisiones de planificación propuestas; confirmar por ejecución real.
- ADR-006 (2026-12-01) — Contexto privado por solicitud. Se eligió reenviar el original acotado y recalcular el contexto en FastAPI para evitar introducir claves de firma o depender de almacenamiento compartido. El SHA-256 vincula el binario con la selección y el consentimiento. Cada solicitud repite el análisis. Las rutas de catálogo parametrizadas amplían el enum a cinco direcciones y conservan los defaults. Pruebas en `tests/test_reference_api.py` y `tests/test_reference_studio.py`.

Agregar nuevas decisiones con fecha, problema, alternativas, elección, consecuencias y prueba. No reescribir historia.

- ADR-007 (2026-12-01) — Composición mediante layouts declarativos. Frente a ampliar los desplazamientos anteriores o duplicar renderizadores por tema, se seleccionan regiones verificadas con un perfil Sobel y de actividad. El motor conserva entrada y cromática, añade metadatos públicos y activa layouts discretos desde influencia 35. La regresión mide compatibilidad de catálogo, zonas seguras y paridad de referencia. [Decisión y pruebas](ADAPTIVE_COMPOSITION_ENGINE.md).

- ADR-008 (2026-12-01) — Admisión cloud y credencial de servicio. El cupo compartido y ponderado limita memoria y CPU en un worker. La credencial controla la entrada directa de referencias y el Studio conserva una cuota por sesión. Se descartó la cuota por IP porque el tráfico de Streamlit puede compartir origen y las cabeceras de cliente no autentican una sesión. La protección es local al worker. Se comprobó el sobre 401/429/503 y la compatibilidad exitosa del catálogo. [Auditoría](CLOUD_SECURITY_AUDIT.md)
