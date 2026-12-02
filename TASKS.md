# Checklist de rúbrica — 100 puntos
Marcar solo si se verificó. Esta lista no calcula una nota docente.

## A — 8 pts
- [x] A1 Consulta paginada limit/skip, timeout, raise_for_status, campos exactos.
- [x] A2 >=150 pinturas con imagen válida, CC0 comprobado por registro, sin duplicados.
- [x] A3 artworks.csv completo (id, accesión, título, artista, año, departamento, cultura, URL; licencia adicional).
- [x] A4 Caché local sin redescarga, máximo 6 hilos, créditos completos, fallos registrados.
## B — 12 pts
- [x] B1 K-means RGB k=5, ancho ≈80, semilla 42, shares ordenados.
- [x] B2 features.csv: RGB HSV share de 5 colores + mean_s mean_v std_v, 38 columnas de features.
- [x] B3 Roles dark/light/accent explícitos, prueba de equivalencia con entrada API.
- [x] B4 Justificación de k, limitación de promedio y aproximación global ponderada; notebook con salidas.
## C — 20 pts
- [x] C1 Rango regresión justificado, clasificación >=20/Other, conteos y factibilidad.
- [x] C2 Split 80/20, semilla 42, stratify clasificación; CV 5 folds solo train, sin leakage.
- [x] C3 DummyRegressor, LinearRegression + scaler, RandomForestRegressor; R² y MAE.
- [x] C4 DummyClassifier, LogisticRegression + scaler, RandomForestClassifier; accuracy y macro-F1.
- [ ] C5 Tabla 6 modelos, test + media/std CV, real vs predicho, confusión; S10/S11.
- [x] C6 Selección predefinida, 2 joblib y 2 meta JSON; versiones y features, error concreto y análisis.
## D — 17 pts
- [x] D1 GET artworks (paginación/filter/limit), palette JSON, palette.png, theme.png title/hud, POST predictions.
- [x] D2 Pydantic 5 HEX/5 shares/finite/suma/limit; errores únicos 404/422 con details.
- [x] D3 lifespan una sola carga, /docs esquemas y respuestas, >=8 pytest TestClient.
- [ ] D4 Evidencias S01–S09 reales y legibles.
## E — 18 pts
- [x] E1 Poster vertical con obra completa, metadatos, muestras HEX y %, créditos.
- [x] E2 Title y HUD únicamente con colores exactos de la paleta; texto >=4.5:1.
- [x] E3 Tres obras de estilos distintos, 9 PNG mínimo, montaje y tabla contraste S12.
- [x] E4 Justificación artística 1 párrafo por obra, legibilidad comprobada.
## F — 10 pts
- [ ] F1 README reproducible desde carpeta limpia (rehidratación sin caché), versión y comandos.
- [ ] F2 Informe 1–2 páginas PDF o Markdown, 11 preguntas, declaración de IA y originalidad.
- [ ] F3 S01–S12 referenciadas y bitácora real de días/horas/dificultades.
- [ ] F4 ZIP con notebooks y salidas, datos, créditos, modelos, outputs; sin caché/venv/secretos.
## Creative Studio — 15 pts
- [ ] O6 Kit de assets (5): card/loading/components/ZIP integrado (2), SO1 (1), justificación (2).
- [ ] O8 Streamlit (5): selector, PNG, predicción y descargas por API (2), SO2 (1), justificación (2).
- [ ] O10 Poster impresión (5): composición editorial A4 300dpi (2), SO3 (1), justificación (2).

## Tests mínimos D
- [x] list OK; pagination; palette JSON; palette PNG; theme PNG title/hud; unknown 404; prediction OK; invalid hex 422.
- [x] Extras: shares/NaN/limit/screen inválidos; filtro; ordering; equivalencia train/inference; no contraste; ZIP/manifest; impresión dpi; licencia/caché (sin red con mocks).

## Candidata de publicación · 10E.6

- [x] Verificar en local autorización previa al multipart, cupo global y recuperación de 429 y 503.
- [x] Medir arranque, consumo por operación y simultaneidad en Windows y conservar evidencia.
- [x] Verificar compatibilidad histórica, aislamiento de sesión y auditorías de dependencias del entorno evaluado.
- [x] Documentar variables, secuencia de publicación y rollback.
- [ ] Confirmar la configuración real del alojamiento y medir capacidad, arranque y límites de borde en Linux.
- [ ] Obtener autorización del propietario tras cumplir la matriz de publicación.
