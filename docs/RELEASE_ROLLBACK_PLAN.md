# Plan de rollback · 10E.6

Procedimiento para un despliegue futuro autorizado. El checkpoint estable conocido de Git es `main` en `b2b9b84`. Antes de publicar, el propietario debe registrar el SHA e ID desplegados de Render, Streamlit y Vercel y sus ajustes. El SHA local de `main` no acredita que los tres servicios estén ejecutando ese commit.

## Preparación y disparadores

Registrar los builds y despliegues anteriores, rama y entrypoint, versiones de Python/Node, variables públicas, nombres de secretos, comandos de arranque y selección de autodespliegue. Confirmar que los artefactos anteriores siguen accesibles antes de cambiar producción. Las credenciales permanecen en los paneles.

Recuperar la versión estable ante OOM o reinicios, fallos de arranque o autenticación persistentes, aumento sostenido de 5xx, pérdida de compatibilidad de catálogo, exposición de datos o saturación que impida la demostración. Una exposición confirmada requiere detener ese acceso y rotar la credencial compartida.

## Secuencia

1. **Vercel.** Retirar el CTA mediante el despliegue estable o un build con `NEXT_PUBLIC_REFERENCE_STUDIO_ENABLED=false`. El flag se incorpora durante el build. Usar Instant Rollback al despliegue anterior si el panel y la retención lo permiten. Validar ruta, canónica, sitemap, robots y descargas. [Instant Rollback](https://vercel.com/docs/instant-rollback)
2. **Streamlit.** Restaurar la versión estable registrada con la rama, el entrypoint y las opciones previas. Si el panel disponible carece de un selector de versión, el propietario debe usar la rama de recuperación aprobada y el procedimiento de la cuenta. Verificar el catálogo y el origen de la API. Una versión anterior de Studio puede carecer del bearer que exige el backend candidato para las rutas privadas. Las rutas históricas siguen públicas.
3. **Render.** En Deploys, seleccionar el artefacto estable disponible y usar Rollback desde el panel. En Free, Render limita la selección a los dos despliegues anteriores más recientes. Comprobar comando, intérprete, workers y variables aplicados antes de reanudar los despliegues automáticos. Algunos ajustes se reutilizan del despliegue elegido y otras opciones mantienen el estado actual del servicio. [Rollbacks de Render](https://render.com/docs/rollbacks) · [Limitaciones de Free](https://render.com/docs/free)
4. **Verificar el conjunto.** Usar HTTPS, comprobar catálogo, Swagger, inferencia y una descarga histórica desde Studio. Confirmar que el CTA público de referencia está inactivo y que el frontend sirve la portada esperada. Revisar arranque, memoria, errores y retención en los paneles. Registrar IDs finales, hora observada y motivo del rollback.

Mantener el orden de recuperación coordinado minimiza el tiempo en que una versión nueva de Studio puede mostrar controles para una API anterior. La versión estable del frontend puede volver antes que los servicios internos. Ajustar cualquier configuración de la candidata desde los paneles del propietario y repetir las comprobaciones antes de reintentar la publicación.
