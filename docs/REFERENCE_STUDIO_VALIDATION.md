# Validación de Reference Studio

## 10E.0 y 10E.1

Base `b2b9b84` en Windows con Python 3.12.10 y Pillow 13.0.0. Pillow confirmó compatibilidad con JPEG, WebP y LittleCMS.

| Comprobación | Antes | Después |
| --- | --- | --- |
| Pytest completo | 73 aprobadas | 103 aprobadas, incluidas 30 nuevas |
| `npm.cmd test` en `web/` | 9 aprobadas | 9 aprobadas |

El primer intento de pytest encontró permisos insuficientes en el directorio temporal predeterminado de Windows. La base y la regresión se ejecutaron con directorios temporales únicos y la caché de pytest desactivada. Se conservó el aviso preexistente de deprecación de TestClient. Node mantuvo su aviso de detección del formato de módulo.

```powershell
$pfTmp = Join-Path $env:TEMP ('pf-10e-' + [guid]::NewGuid().ToString('N'))
.venv/Scripts/python.exe -m pytest tests/ -q --tb=short -p no:cacheprovider --basetemp $pfTmp

cd web
npm.cmd test
```

Las pruebas nuevas cubren los tres formatos, WebP sin pérdida, animaciones, transparencia, orientación, metadatos, ICC, niveles de gris de 16 bits, límites de tamaño, archivos malformados, muestras estrechas y repetición de llamadas sin archivos ni estado compartido. Comparan las 38 características con las de inferencia para el mismo payload, el muestreo RGB con la extracción del catálogo y los pares AA/AAA con el cálculo original.

## CPU y memoria observadas

Se analizó un PNG RGBA sintético por tamaño en procesos de Python nuevos. El tiempo se midió alrededor de `analyze_reference` después de importar dependencias y leer los bytes. La memoria máxima es el conjunto de trabajo del proceso entero en Windows.

| PNG RGBA | Bytes codificados | Tiempo de pared | Tiempo de CPU | Memoria máxima |
| --- | ---: | ---: | ---: | ---: |
| 160 × 96 | 384 | 0,106 s | 0,234 s | 168,2 MiB |
| 4000 × 3000 | 52 738 | 0,316 s | 1,031 s | 257,2 MiB |

Son mediciones puntuales con entradas sintéticas. La configuración de concurrencia y tiempos de espera requiere una prueba en el entorno de destino.

## Compatibilidad de despliegue

`requirements-api.txt` ya fija Pillow, NumPy, SciPy y scikit-learn. El motor usa esas dependencias, bytes en memoria y código portable. La comprobación de Linux fue estática porque WSL carece de una instalación disponible en este equipo. Quedan por verificar los códecs del build Linux y la memoria con el servidor y los modelos cargados. El manifiesto API todavía requiere revisar multipart al diseñar el transporte de 10E.4.

## 10E.2 — Cinco direcciones

- Antes, 103 pruebas aprobadas en 18,17 s. Después, **110 aprobadas en 27,16 s**, incluidas siete nuevas. Se mantuvo la advertencia de Starlette sobre TestClient.
- Se compararon 24 huellas SHA-256 de pantallas, pósteres, PNG de kits y ZIP de NOCTURNE, ATLAS y ORBIT con los mismos renders del commit `69ace07` en el mismo entorno. Las 24 coincidieron.
- Strict dio un mínimo de texto de **6,4885:1** para SYNAPSE y **7,2938:1** para ELYSIUM en Title, HUD y kit. Los pósteres alcanzaron mínimos de **15,9323:1** y **13,1404:1** con sus fondos editoriales. El validador comprobó el respaldo del glifo y su preservación al terminar cada nuevo render.
- Para Flexible se usó CMA 122351, con máximo interno de **4,3832:1**. Strict lo rechazó. Flexible registró `#FFFFFF` auxiliar para texto y obtuvo un mínimo de **4,9907:1** en ambos temas. Las superficies y ornamentos usaron colores de la paleta.
- El inventario PNG confirmó 1920 × 1080 en Title, HUD y carga, 512 × 768 en carta, 1024 × 1024 en atlas, 1240 × 1754 en póster y 2480 × 3508 en A4. Pillow leyó 299,9994 DPI en ambas impresiones. Las cartas y atlas conservaron RGBA con alfa binario y los ZIP pasaron verificación de integridad y reproducibilidad.
- Los diez originales de comparación conservaron CMA 141168, Strict y 1920 × 1080. Al comparar las parejas de imágenes reducidas a 192 × 108, la fracción mínima de píxeles distintos fue 53,05 % en Title y 28,18 % en HUD. Es una comprobación del render, con revisión perceptual pendiente.

```powershell
.venv/Scripts/python.exe -m scripts.generate_art_directions
$p = Join-Path $env:TEMP ('pf-10e2-full-' + [guid]::NewGuid())
.venv/Scripts/python.exe -m pytest tests/ -q -p no:cacheprovider --basetemp $p --tb=short
```

La guía enumera la evidencia que debe revisar el propietario. Los 33 archivos generados están bajo `outputs/reference_studio/10E.2/`. La revisión se limita al motor local y sus salidas de Windows. [Guía de arte y vínculos a la evidencia](ART_DIRECTION_GUIDE.md).
