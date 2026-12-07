# Evidencia de la Fase 8

## Infraestructura y verificación previa

- Dokploy v0.31.4 en el VPS existente. El panel reportó Traefik y su PostgreSQL saludables, 4 CPU lógicas, 7,75 GiB de RAM total con 4,29 GiB en uso y 95,8 GiB de disco con 34,5 GiB en uso. Esta lectura corresponde al 7 de diciembre de 2026 y no representa una garantía de capacidad bajo carga.
- Cloudflare resolvió `ai-atlas.azca.click` (registro `A` sin proxy, TTL `300`) hacia el VPS (`13.140.40.36`). Dokploy configuró el dominio HTTPS con Let's Encrypt para el servicio `web` en el puerto interno `3000` y redirección `HTTP 308` de HTTP a HTTPS. El despliegue usa el VPS y la zona existentes, sin contratar recursos nuevos.
- El Compose de producción local migró desde vacío, cargó 100 fichas y recuperó las 100 desde un volcado. Se verificó que la API y la ingesta no pueden actualizar `models`, que el rol API puede actualizar la cuota y que 73 fuentes de ingesta real registraron éxito con el rol de ingesta.
- El [PR inicial](https://github.com/iovargasjeff/ai-atlas/pull/1) pasó [CI](https://github.com/iovargasjeff/ai-atlas/actions/runs/47880425704) y la [auditoría de fuentes](https://github.com/iovargasjeff/ai-atlas/actions/runs/47880425540). CI incluye 20 pruebas de API, 4 de navegador y una restauración en el Compose de producción.

## Corrección de red y publicación automatizada

- En el primer intento desde `main` (`6002b44`), `web` quedó `unhealthy` porque otro proyecto del VPS compartía el alias `api` en `dokploy-network`. El [PR #3](https://github.com/iovargasjeff/ai-atlas/pull/3) asignó el alias privado `atlas-api` en la red interna `backend` (`a0a34a5`), pasó [CI de `main`](https://github.com/iovargasjeff/ai-atlas/actions/runs/47885971964) y completó el primer despliegue HTTPS verificado en [Producción #47887691955](https://github.com/iovargasjeff/ai-atlas/actions/runs/47887691955) (1m 04s).
- Para validar la entrega automática de una modificación inocua, el [PR #2](https://github.com/iovargasjeff/ai-atlas/pull/2) añadió el SHA abreviado en la etiqueta de la cabecera junto a GitHub (`bfe0e9b`), pasó [CI de PR](https://github.com/iovargasjeff/ai-atlas/actions/runs/47888130666), [CI de `main`](https://github.com/iovargasjeff/ai-atlas/actions/runs/47888824543) y se desplegó automáticamente en [Producción #47889432018](https://github.com/iovargasjeff/ai-atlas/actions/runs/47889432018) (1m 20s).
- La [página de despliegues](https://github.com/iovargasjeff/ai-atlas/deployments) conserva el estado por commit, el README expone los badges de CI y Producción, el endpoint [/api/health](https://ai-atlas.azca.click/api/health) devuelve estado, SHA completo y 100 fichas, y la cabecera pública muestra `Producción · <SHA>` junto al enlace a GitHub.

## Prueba real de rollback, copias y acceso público

- **Rollback en vivo:** se ejecutó `workflow_dispatch` con `restore_sha=a0a34a5c9ea67051ad4a5730185eeb353ed41279` en [Producción #47889841673](https://github.com/iovargasjeff/ai-atlas/actions/runs/47889841673) (33 s). `/api/health` confirmó `release: a0a34a5c9ea67051ad4a5730185eeb353ed41279` y `models: 100` preservando la base de datos.
- **Restauración a último `main`:** se ejecutó `workflow_dispatch` sin `restore_sha` en [Producción #47889979175](https://github.com/iovargasjeff/ai-atlas/actions/runs/47889979175) (30 s), restableciendo `bfe0e9b3e8e96572826eb286b9631d5afdcba0e7` y `models: 100`.
- **Tareas programadas en Dokploy (`America/Lima`):** copia diaria (`25 3 * * *`), verificación semanal de restauración (`55 3 * * 1`) e ingesta diaria (`17 5 * * *`) habilitadas. Se ejecutaron manualmente la copia (`6ETOZmOvmlHWxx7CjCNrb`, `done`) y la verificación de restauración (`atbVdbBj3OvVBHdjkRp5b`, `done`) contra el contenedor `db` de producción.
- **Acceso público sin sesión y aislamiento:** validado en navegador sin sesión y por HTTPS en `https://ai-atlas.azca.click` (`HTTP 200` en `/`, `/models`, `/models/openai/gpt-1`, `/timeline`, `/compare`, `/chat` y `/api/health`; redirección `HTTP 308` desde HTTP). El proxy server-side respondió en `/api/atlas/compare` (2 modelos) y `/api/atlas/chat` (respuesta citada de GPT-1 con enlace a `openai.com` y abstención `insufficient_evidence` ante modelo inexistente). Los puertos `7860` (FastAPI) y `5432` (PostgreSQL) permanecen cerrados externamente.

## Límites de la configuración

El rollback vuelve a desplegar el árbol de una revisión anterior y conserva el volumen PostgreSQL sin revertir migraciones. Las copias programadas se guardan en el volumen `backups` del mismo VPS y las credenciales permanecen en Dokploy. La recuperación híbrida con BGE-M3 se ejecutó en evaluación local; el VPS usa SQL y búsqueda textual para reservar memoria en el servidor compartido. El asistente aplica un límite global de 20 consultas diarias; Gemini (`gemini-3.1-flash-lite`) está configurado con clave válida y degrada automáticamente a modo extractivo citado cuando el proveedor devuelve `HTTP 503` por alta demanda.
