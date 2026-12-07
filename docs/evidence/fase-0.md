# Evidencia de la Fase 0

Verificación del 7 de diciembre de 2026. [Repositorio público](https://github.com/iovargasjeff/ai-atlas) · [PR #1](https://github.com/iovargasjeff/ai-atlas/pull/1)

## Verificaciones

| Comprobación | Resultado |
|---|---|
| `uv sync --locked`, Ruff, mypy y pytest | CI exitoso. Las cuatro pruebas de salud pasaron también en Windows con Python 3.12.13. |
| `npm ci`, ESLint y TypeScript | CI exitoso con Node 22.23.5 y el lockfile. |
| `docker compose up --build --detach --wait --wait-timeout 120` y `bash scripts/smoke-compose.sh` | CI construyó la web y la API, arrancó PostgreSQL con pgvector, comprobó ambas rutas de salud, verificó la portada y obtuvo distancia coseno cero entre dos vectores iguales. |
| Exclusión de datos y credenciales | Git ignoró ejemplos de `.env`, entornos Python y datos locales. El índice se revisó para descartar rutas privadas y patrones comunes de credenciales. |

El workflow `CI / verify` terminó correctamente para la implementación del PR. [Ejecución](https://github.com/iovargasjeff/ai-atlas/actions/runs/47755075755)

## Incidencias resueltas

- Docker Desktop estaba detenido al inicio. Se inició el daemon antes de descargar las imágenes y construir los servicios.
- Pytest no resolvía el paquete local `app`. Se configuró su ruta de importación en `pyproject.toml`. Las pruebas usan `httpx2` como cliente de prueba compatible con la versión fijada de Starlette.
- ESLint 10 introducía versiones de pares incompatibles con plugins de `eslint-config-next`. Se fijó ESLint 9.39.5, compatible con esas dependencias y marcado como fuera de soporte por npm. La actualización deberá esperar versiones compatibles de los plugins.
- Un error de transcripción en el digest de Node impidió resolver la imagen web. Se corrigió con el digest del índice publicado por el registro.

## Cierre de la Fase 0

Se verificó nuevamente el smoke test local con Compose y la exclusión de `.env` en Git. El VPS personal con Dokploy es el destino acordado. La configuración del VPS y el uso real de Gemini se verifican en las fases 8 y 4, respectivamente. [ADR 0001](../adr/0001-entorno-y-proveedores.md)
