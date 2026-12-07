# AI Atlas

[![CI](https://github.com/iovargasjeff/ai-atlas/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/iovargasjeff/ai-atlas/actions/workflows/ci.yml) [![Producción](https://github.com/iovargasjeff/ai-atlas/actions/workflows/deploy.yml/badge.svg?branch=main)](https://github.com/iovargasjeff/ai-atlas/deployments) [Abrir AI Atlas](https://ai-atlas.azca.click)

Plataforma académica para explorar modelos de IA de texto, imagen y video. Incluye un catálogo histórico con 100 fichas revisadas, comparaciones y un asistente RAG con citas verificables.

## Inicio local

Con Docker y Docker Compose v2 o posterior, ejecuta desde la raíz:

```sh
docker compose up --build --detach --wait
docker compose run --rm bootstrap
```

- Web en [localhost:3000](http://127.0.0.1:3000).
- Liveness en [localhost:7860/health/live](http://127.0.0.1:7860/health/live).
- Readiness en [localhost:7860/health/ready](http://127.0.0.1:7860/health/ready), con PostgreSQL y la extensión `vector`.
- OpenAPI en [localhost:7860/docs](http://127.0.0.1:7860/docs).

El arranque local funciona con los valores de Compose. La base de desarrollo usa autenticación local de confianza y queda en una red privada de Compose, sin puerto publicado.

Para activar Gemini en desarrollo, abre el `.env` de la raíz y completa únicamente `GEMINI_API_KEY=`. Si todavía necesitas crear el archivo, copia `.env.example` a `.env`, que Git excluye. El modelo configurado es `gemini-3.1-flash-lite` y Compose limita el chat a 20 solicitudes por día. Con la clave vacía el chat sigue en modo extractivo. Una vez guardada, aplica el cambio con `docker compose up -d api`. [Crear una clave en Google AI Studio](https://aistudio.google.com/apikey)

```sh
bash scripts/smoke-compose.sh
docker compose down
```

En Windows, el script también se puede ejecutar con Git Bash.

## Verificaciones sin Docker

API (desde `apps/api`, con uv):

```sh
uv python install
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked pytest -q
```

Con acceso a PostgreSQL, desde `apps/api` aplica el esquema con `uv run --locked alembic upgrade head` y carga las semillas con `uv run --locked python -m app.catalog.seed`. Configura `DATABASE_URL` en el entorno del proceso, o usa `MIGRATION_DATABASE_URL` para migrar y `ETL_DATABASE_URL` para cargar datos. La integración de pytest usa una base temporal indicada mediante `ATLAS_TEST_DATABASE_URL`.

El índice se puede preparar desde `apps/api` con `uv run --locked --group knowledge python -m app.knowledge.cli reindex --pending`. La primera ejecución descarga BGE-M3 en la caché local. Para medir la recuperación, usa `uv run --locked --group knowledge python -m app.knowledge.cli evaluate`.

La API aplica búsqueda semántica cuando se inicia con el grupo `knowledge` y `ATLAS_SEMANTIC_ENABLED=1`. El contenedor liviano sirve consultas estructuradas y recuperación léxica cuando el índice ya está cargado. El reporte de cobertura se genera con `uv run --locked python -m app.catalog.coverage` desde `apps/api`.

Web (desde `apps/web`, con la versión de Node indicada en `.node-version`):

```sh
npm ci
npm run lint
npm run typecheck
npm run build
```

Con Compose y el catálogo local inicializado, ejecuta `npx playwright install chromium` y `npx playwright test` desde `apps/web`.

## Despliegue en producción

AI Atlas está publicado en [ai-atlas.azca.click](https://ai-atlas.azca.click) sobre un VPS personal con Dokploy, Traefik (HTTPS con Let's Encrypt) y Docker Compose (`compose.production.yaml`). Next.js es el único punto de entrada público; FastAPI (`atlas-api`) y PostgreSQL con `pgvector` operan en redes internas sin puertos publicados. Los despliegues se promueven automáticamente desde `main` tras CI verde y registran su estado en [GitHub Deployments](https://github.com/iovargasjeff/ai-atlas/deployments). [Guía de despliegue](docs/DESPLIEGUE_Y_ENTREGA.md) · [Evidencia de la Fase 8](docs/evidence/fase-8.md)

## Diseño y alcance

- [Arquitectura y estructura del monorepo](docs/ARQUITECTURA.md)
- [Fuentes y políticas de ingesta ETL](docs/FUENTES_Y_ETL.md)
- [Modelo de datos y RAG](docs/MODELO_DATOS_Y_RAG.md)
- [Fases y criterios de aceptación](docs/FASES_DESARROLLO.md)
- [Despliegue y entrega](docs/DESPLIEGUE_Y_ENTREGA.md)
- [Decisiones de hosting y acceso](docs/adr/0001-entorno-y-proveedores.md)
- [Evidencia de la Fase 0](docs/evidence/fase-0.md) · [Fase 7](docs/evidence/fase-7.md) · [Fase 8](docs/evidence/fase-8.md)

El código original del repositorio se publica bajo la [licencia MIT](LICENSE). Los materiales de terceros se rigen por sus propias licencias y condiciones.
