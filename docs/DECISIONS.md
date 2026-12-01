# Registro de decisiones técnicas (ADR ligero)
- ADR-001: monolito Python + Streamlit por HTTP; CSV/JSON/joblib. Motivo: alcance académico, reproducibilidad, menos dependencias.
- ADR-002: features calculadas desde paleta canonizada y estadísticas ponderadas. Motivo: contrato de inferencia idéntico a entrenamiento. No son estadísticas exactas de píxeles originales.
- ADR-003: CV sobre train, regla de selección antes de test, modelos persistidos ajustados a train. Motivo: evitar selección sobre holdout.
- ADR-004: colores estrictos en pantallas, error explícito si no hay contraste suficiente. Motivo: no inventar colores ni afirmar cumplimiento imposible; consultar al docente si exige render para todas las obras.
- ADR-005: kit + Streamlit + print; estética de herramienta profesional y reutilización de componentes. Decisiones de planificación propuestas; confirmar por ejecución real.

Agregar nuevas decisiones con fecha, problema, alternativas, elección, consecuencias y prueba. No reescribir historia.
