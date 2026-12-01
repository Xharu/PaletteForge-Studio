# Palette Forge Studio / Development starter
**Release 0.1 — planificación aprobable, no implementación terminada**

Un laboratorio cromático para convertir arte de dominio público en identidades visuales de videojuegos. El producto debe funcionar localmente, ser reproducible y tener acabados de herramienta profesional.

## Arranque en Antigravity (Windows)
1. Extraer este ZIP en una carpeta de trabajo, por ejemplo `C:\Projects\PaletteForge_Studio`. Abrir esa carpeta raíz en Antigravity, no una carpeta superior.
2. Comprobar en PowerShell: `py -0p`, `git --version`. Recomendación: Python 3.12 de 64 bits; si no está instalado, descargarlo de https://www.python.org/downloads/ y Git de https://git-scm.com/downloads. Python >=3.10 es obligatorio.
3. En la terminal de la raíz: `git init`, `git add .`, `git commit -m "chore: initialize project specification"`. Si Git pide identidad, configurar la local según tu elección; no publicar el repositorio ni incluir datos personales en capturas.
4. Crear una conversación nueva, comprobar que Antigravity carga `AGENTS.md` como regla de workspace; seleccionar un modelo rápido y pegar exclusivamente el contenido de `prompts/00_bootstrap.md`.
5. Autorizar instalación de paquetes en `.venv` y acceso a red solo para dependencias y fuentes permitidas. Revisar cada cambio antes de aceptarlo. No ejecutar los siguientes prompts hasta que se cumpla el criterio de cierre del anterior.
6. Leer `PLAN.md` y seguir el orden de `prompts/`. Abrir conversación nueva al cambiar de fase; el archivo `PROGRESS.md` conserva el estado. Cambiar a un modelo avanzado en C, revisión de contratos y auditoría; usar rápido en tareas mecánicas. No lanzar agentes en paralelo.

## Comandos de entorno (si deseas hacerlo tú)
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```
`requirements.txt` se creará y fijará en fase 00 tras verificar dependencias; por ahora hay solo especificaciones. Usar el ejecutable de `.venv` evita cambiar políticas de PowerShell. En Linux, `python3 -m venv .venv` y `.venv/bin/python`.

## Qué contiene este starter
- Enunciado original sin cambios, reglas, arquitectura, contratos, dirección artística, plan, rúbrica, registro de progreso y prompts cortos.
- Árbol de destino y tokens visuales iniciales de la interfaz Studio (no son paletas de pinturas).
- No contiene datos descargados, modelos entrenados, aplicación ejecutable ni evidencias ficticias. Los archivos vacíos `.gitkeep` solo conservan directorios.

## Límites
No hace falta GPU, suscripción adicional, API de IA ni motor de videojuegos. Una CPU moderna y almacenamiento local bastan para el dataset propuesto; usar hilos limitados y medir tiempos. Si se usan recursos externos adicionales, únicamente gratuitos, sin clave y con licencia compatible registrada. No usar imágenes de internet como assets del juego: generarlos con Pillow desde los cinco colores reales.

## Referencias
- Antigravity Rules: https://antigravity.google/docs/rules/
- Prompting: https://antigravity.google/docs/learn/prompting
- Configuración: https://antigravity.google/docs/ide-settings
- Fuente de obras: https://openaccess-api.clevelandart.org/
- WCAG: https://www.w3.org/TR/WCAG21/#contrast-minimum

El enunciado del docente prevalece sobre decisiones de este kit. Revisar personalmente cada fase y registrar el uso de IA, capturas y horas reales.
