# Guía de Reference Studio · 10E.4

Desde la raíz del repositorio, inicia FastAPI y Streamlit en dos terminales PowerShell.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
$env:PALETTEFORGE_API_URL = 'http://127.0.0.1:8000'
.\.venv\Scripts\python.exe -m streamlit run studio/app.py --server.address 127.0.0.1 --server.port 8501
```

1. Abre `http://127.0.0.1:8501` y selecciona **Reference Studio**, debajo de **Art Gallery**.
2. Selecciona o arrastra un PNG, JPG, JPEG o WebP estático de hasta 10 MB que tengas autorización para usar. Para probar, abre `outputs/reference_studio/10E.3/references/grid.png`. Verás la vista previa, el nombre local, las dimensiones y el peso.
3. Pulsa **Analyze Reference**. Revisa las proporciones, los roles, los contrastes, los descriptores y el tema recomendado. Descarga la paleta JSON, las variables CSS o el análisis si los necesitas.
4. Mantén `AUTO` o elige un tema. Selecciona **Palette Only**, **Palette + Style** o **Palette + Style + Composition**. Ajusta la influencia en los dos últimos niveles. La escala modifica la adaptación procedural. En el panel avanzado puedes editar el contenido y activar variaciones con una semilla reproducible.
5. Si la paleta es incompatible con Strict, revisa la advertencia y activa Flexible explícitamente. Flexible permite blanco o negro en el texto cuando hace falta alcanzar 4,5:1.
6. Elige un recurso, pulsa su botón de generación y descarga el PNG o el ZIP. El ZIP incluye la carta, la carga, el atlas y sus manifiestos. Para incorporar la imagen en un póster, activa el consentimiento para ese recurso. La versión incorporada usa la paleta extraída.
7. Pulsa **Use as active reference** para usar la referencia en Palette Inspector, Game Themes, Game Asset Kit, Prediction Lab y Print Studio. Año y departamento en Prediction Lab son estimaciones experimentales. Regresa al catálogo desde la barra lateral o selecciona una obra en Art Gallery. Puedes reemplazar o eliminar la imagen desde Reference Studio.

Las cargas se mantienen en la sesión y se envían al backend configurado al ejecutar acciones. En una instalación futura en Streamlit Cloud el operador debe configurar `PALETTEFORGE_API_URL` con el origen HTTPS aprobado. El catálogo y el entrenamiento no incorporan la imagen. Una descarga queda en el dispositivo. Si el servicio está ocupado, se está iniciando o agota el tiempo, vuelve a la acción cuando responda. [Política de transporte y retención](REFERENCE_STUDIO_SECURITY.md) · [Casos de validación](REFERENCE_STUDIO_VALIDATION.md#10e4--fastapi-y-streamlit).
