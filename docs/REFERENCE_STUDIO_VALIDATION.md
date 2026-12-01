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
