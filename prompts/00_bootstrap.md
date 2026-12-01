Trabaja solo esta fase. Aplica AGENTS.md y lee PROGRESS.md; consulta únicamente los apartados indicados. No ejecutes fases siguientes. Al cerrar, actualiza TASKS.md solo con pruebas reales, PROGRESS.md y, si corresponde, docs/DECISIONS.md. Devuelve resumen de cambios, comandos, resultados, bloqueos y próximo prompt.

# Fase 00 — Bootstrap
Lee ARCHITECTURE.md (responsabilidades y ciclo), DATA_CONTRACTS.md (encabezados) y REQUIREMENTS.md §2, §7 preparación. No replantees arquitectura.
1. Verifica Python >=3.10 y Git. Usa .venv local, no global; crea entorno si falta. Instala solo dependencias necesarias: requests, pandas, numpy, scikit-learn, matplotlib, pillow, joblib, fastapi, uvicorn, httpx, pydantic v2, pytest, jupyter/ipykernel (notebooks). Streamlit se incorpora en fase 07; truststore solo si aparece error TLS. Fija versiones comprobadas en requirements.txt; no adivines versiones ni las actualices luego sin motivo. Registrar Python.
2. Crea app/__init__.py, scripts/__init__.py y app/config.py para rutas pathlib, seed 42, ancho 80, k=5, max_workers=6. Rutas relativas a raíz; sin credenciales. Configura test mínimo de imports/configuración, y README provisional con comandos de entorno y pruebas. No implementes algoritmos ni endpoints.
3. Ejecuta import smoke test y pytest acotado. No redescargues dependencias innecesariamente. No descargues pinturas, entrenes modelos, ni abras navegador. Si el entorno falla, informa comando exacto y error.
Cierre: versión real, dependencias fijadas, smoke test real, configuración importable. Próximo: 01_collect.
