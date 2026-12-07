# Evidencia de la Fase 8

## Infraestructura y verificación previa

- Dokploy v0.31.4 en el VPS existente. El panel reportó Traefik y su PostgreSQL saludables, 4 CPU lógicas, 7,75 GiB de RAM total con 4,29 GiB en uso y 95,8 GiB de disco con 34,5 GiB en uso. Esta lectura corresponde al 7 de diciembre de 2026 y no representa una garantía de capacidad bajo carga.
- Cloudflare resolvió `ai-atlas.azca.click` hacia el VPS. Dokploy configuró el dominio HTTPS para el servicio Next.js en el puerto 3000. El despliegue usa el VPS y la zona existentes, sin contratar recursos nuevos.
- El Compose de producción local migró desde vacío, cargó 100 fichas y recuperó las 100 desde un volcado. Se verificó que la API y la ingesta no pueden actualizar `models`, que el rol API puede actualizar la cuota y que 73 fuentes de ingesta real registraron éxito con el rol de ingesta.
- El [PR inicial](https://github.com/iovargasjeff/ai-atlas/pull/1) pasó [CI](https://github.com/iovargasjeff/ai-atlas/actions/runs/47880425704) y la [auditoría de fuentes](https://github.com/iovargasjeff/ai-atlas/actions/runs/47880425540). CI incluye 20 pruebas de API, 4 de navegador y una restauración en el Compose de producción.

## Verificación de la versión publicada

La [página de despliegues](https://github.com/iovargasjeff/ai-atlas/deployments) conserva el resultado por commit y el endpoint [de salud](https://ai-atlas.azca.click/api/health) muestra el SHA completo y el número de fichas. La etiqueta de la cabecera muestra el SHA abreviado. El historial de despliegues y el [workflow Producción](https://github.com/iovargasjeff/ai-atlas/actions/workflows/deploy.yml) permiten volver a comprobar los resultados del pipeline.

## Límites de la configuración

Se probó la promoción y la restauración de un SHA anterior en un remoto Git de prueba. El rollback vuelve a desplegar el árbol de una revisión y conserva el volumen PostgreSQL. Las copias programadas se guardan en el VPS y las credenciales permanecen en Dokploy. La recuperación híbrida con BGE-M3 se ejecutó en evaluación. El VPS usa SQL y búsqueda textual para reservar memoria en el servidor compartido. El asistente tiene un límite global de 20 consultas diarias. Gemini puede degradar al modo extractivo citado si devuelve un error de disponibilidad.
