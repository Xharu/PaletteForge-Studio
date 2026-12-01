# Plan / ejecución por puertas de calidad
Objetivo: 85 puntos obligatorios primero; 15 opcionales solo después. Modelo rápido = implementación delimitada; avanzado = razonamiento metodológico/revisión; seleccionar equivalentes disponibles en tu cuenta. El costo de cuota no se conoce y no se promete un porcentaje de ahorro. No activar subagentes.

| Orden | Prompt | Alcance | Modelo | Cierre |
|---|---|---|---|---|
| 00 | 00_bootstrap | entorno, manifiesto, configuración, smoke test | rápido | imports, Python y dependencias verificados |
| 01 | 01_collect | piloto y dataset CC0 | rápido | piloto válido, luego >=150 imágenes válidas |
| 02 | 02_palettes | extracción y contratos | rápido | 38 features, equivalencia, roles y reportes |
| 03 | 03_train | ML riguroso | avanzado | seis modelos/CV/artefactos y gráficos |
| 04 | 04_render | motor gráfico obligatorio | rápido; avanzado si bloqueo | 3 obras × 3 imágenes, contraste verificado |
| 05 | 05_api | API y pruebas | rápido; auditoría avanzada | cinco rutas, >=8 pruebas, S01–S09 |
| 06 | 06_asset_kit | Creative Studio 6 | rápido | kit ZIP real y prueba + SO1 |
| 07 | 07_studio | Creative Studio 8 | rápido | UI funcional por HTTP + SO2 |
| 08 | 08_print | Creative Studio 10 | rápido | print editorial + SO3 |
| 09 | 09_delivery | informe, evidencias, empaquetado | avanzado para auditoría | pruebas finales y ZIP limpio |

## Cadencia de 7 días (orientativa)
Día 1: 00–01. Día 2: 02. Día 3: 03. Día 4: 04. Día 5: 05. Día 6: 06–08 según capacidad. Día 7: 09. Registrar horas reales; no copiar estimaciones como bitácora.

## Operativa de cuota
- Abrir conversación por fase o subfase, no por cada línea; pegar solo prompt respectivo. Las fases que duran más pueden separarse en piloto/escala o test/implementación.
- Limitar logs: mostrar últimas 30–50 líneas y errores, no datasets. No solicitar explicación larga en cada interacción; sí pedir explicación dirigida para defensa cuando haga falta.
- Al cerrar fase: `git status`, revisar diff, ejecutar tests indicados, registrar resultado y commit manual. Si hay error, una corrección focalizada; tras dos fallos detenerse y escalar con contexto mínimo.
- Reutilizar datos y modelos; los procesos Python locales no consumen tokens durante su cálculo, pero el agente sí consume cuota al planificar, llamar herramientas y leer resultados. Ejecutar procesos largos manualmente si conviene.
- Mantener respeto de `.gitignore` y no leer binarios desde chat. Si el agente no puede inspeccionar caché ignorada, verificar mediante comando del programa que solo imprime conteos/metadatos.
- Al cambiar de modelo: abrir sesión nueva, leer PROGRESS.md y el prompt siguiente; no pedir reauditoría global. No agregar al contexto automáticamente todo REQUIREMENTS.md; consultar solo sección relevante por fase.

## Reserva de calidad
C, contratos B→C→D y contraste E requieren revisión cuidadosa. No optimizar métricas a costa de fuga; el docente acepta resultados modestos. Si falta tiempo, posponer opcionales y terminar la rúbrica obligatoria. No convertir el prototipo en plataforma empresarial.
