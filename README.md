# Palette Forge Studio

Proyecto Palette Forge Challenge. Abrir primero `START_HERE.md`.

La implementación completa se desarrollará por fases (`00`–`09`). La fuente de requisitos es `REQUIREMENTS.md`; la arquitectura, contratos de datos, sistema de diseño y progreso están en `ARCHITECTURE.md`, `DATA_CONTRACTS.md`, `DESIGN_SYSTEM.md` y `PROGRESS.md`.

## Entorno (Fase 00 — Bootstrap)

- **Python:** 3.12.10 (entorno virtual local `.venv`)
- **Dependencias:** fijadas en `requirements.txt`

### Comandos básicos (Windows PowerShell)

Activar entorno virtual (opcional si se invoca directamente `.\.venv\Scripts\python.exe`):

```powershell
.\.venv\Scripts\Activate.ps1
```

Verificar importaciones de configuración:

```powershell
.\.venv\Scripts\python.exe -c "import app, scripts; from app import config; print(config.ROOT_DIR)"
```

Ejecutar pruebas iniciales:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_bootstrap.py -v
```
