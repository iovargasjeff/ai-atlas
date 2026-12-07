# Infraestructura, CI/CD y entrega académica

## 1. Infraestructura del VPS

```mermaid
flowchart LR
  USER[Navegador público] -->|HTTPS| PROXY[Traefik de Dokploy]
  subgraph VPS[VPS personal con Dokploy y Docker Compose]
    PROXY -->|Puerto interno 3000| WEB[Next.js]
    WEB -->|Red privada y credencial de servicio| API[FastAPI]
    API -->|Red de base de datos y rol de lectura| DB[(PostgreSQL y pgvector)]
    ETL[Contenedor de ingesta] -->|Rol de escritura| DB
    DB --- VOL[Volumen persistente]
  end
  API -->|HTTPS| LLM[Gemini API]
  ETL -->|HTTPS| SRC[Fuentes autorizadas]
  GH[GitHub Actions] -->|Despliegue tras CI verde| VPS
```

En la Fase 8 se preparará la configuración Compose de producción. La configuración de desarrollo del repositorio usa autenticación de confianza en PostgreSQL y publica la web y la API en el loopback local. En producción, PostgreSQL tendrá autenticación con credenciales, redes privadas y roles separados para API, ETL y migraciones. El volumen de PostgreSQL deberá sobrevivir a los despliegues y tener copias de seguridad con restauración probada.

Crear un servicio **Docker Compose** en Dokploy, con GitHub como origen y `main` como rama de producción. Configurar el dominio con DNS apuntando al VPS y habilitar HTTPS en **Domains** para el servicio web y su puerto interno `3000`. Mantener FastAPI y PostgreSQL sin publicación de puertos en el host. Para la inicialización de pgvector, incorporar el SQL a la imagen o provisionarlo mediante el mecanismo de archivos de Dokploy. Los archivos montados directamente desde el checkout pueden perderse al volver a clonar en un despliegue. [Docker Compose en Dokploy](https://docs.dokploy.com/docs/core/docker-compose) · [Dominios](https://docs.dokploy.com/docs/core/docker-compose/domains)

El navegador usará el proxy server-side de Next.js en `/api/atlas/...`. El servidor web enviará únicamente rutas permitidas a `http://api:7860` en la red interna y usará una credencial de servicio. Aplicar límites persistentes por cliente y globales antes de exponer el chat. Verificar la capacidad del VPS para los builds, PostgreSQL y BGE-M3, y medir la memoria, los tiempos de arranque y las latencias antes de producción.

## 2. Variables de entorno

| Variable | Componente | Secreto |
|---|---|---|
| DATABASE_URL | API, rol de lectura | Sí |
| ETL_DATABASE_URL | Contenedor de ingesta, rol de escritura | Sí |
| MIGRATION_DATABASE_URL | Tarea de migración protegida | Sí |
| GEMINI_API_KEY | API | Sí |
| GEMINI_MODEL | API | No |
| EMBEDDING_MODEL / EMBEDDING_REVISION | API y ETL | No |
| HF_TOKEN | API o ETL si es necesario, permisos mínimos | Sí |
| OPENROUTER_API_KEY / AA_API_KEY / GITHUB_TOKEN | ETL según proveedor | Sí |
| ATLAS_API_URL | Servidor web, `http://api:7860` en Docker | No |
| ATLAS_SERVICE_TOKEN | Servidor web y API | Sí |
| DOKPLOY_API_KEY | Entorno protegido de GitHub Actions en la Fase 8 | Sí |
| APP_ENV / LOG_LEVEL / CHAT_DAILY_LIMIT | API | No |

En desarrollo, completar solo `GEMINI_API_KEY=` en el `.env` de la raíz. La plantilla deja la clave vacía y fija `gemini-3.1-flash-lite` como modelo local. El límite diario por defecto de la aplicación es 20 consultas y la cuota efectiva del proveedor depende del proyecto. En producción, guardar la clave y las credenciales de aplicación en **Environment** del servicio de Dokploy. Compose declara qué variables recibe cada contenedor. `GEMINI_API_KEY` se pasa solo a FastAPI y las variables `NEXT_PUBLIC_*` se reservan para configuración pública. [Precios de Gemini](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.1-flash-lite) · [Variables de Compose en Dokploy](https://docs.dokploy.com/docs/core/docker-compose#environment)

## 3. Workflows y controles de despliegue

| Workflow | Trigger | Pasos y gates |
|---|---|---|
| `ci.yml` | PR y push a `main` | Lint, typecheck, tests y build. Agregar verificación de migraciones al incorporar el esquema. |
| `deploy.yml` | CI exitoso de `main` | Ejecutar las migraciones aprobadas, desplegar el Compose en Dokploy, verificar servicios y registrar SHA y URL pública. |
| `ingest.yml` | Cambios de fuentes en PR, schedule y `workflow_dispatch` | Auditar conectores con una base temporal y un rol ETL restringido, publicar informes y preparar revisión semanal. La ingesta persistente se configura dentro del VPS en la Fase 8. |

Proteger `main` y desactivar el despliegue directo por push de la integración Git. El workflow de despliegue será el punto de entrada autorizado a Dokploy y deberá comprobar que la versión desplegada coincide con el SHA que aprobó CI. Guardar la credencial de despliegue en GitHub Actions con alcance mínimo. [Despliegue automatizado en Dokploy](https://docs.dokploy.com/docs/core/auto-deploy)

### Programación de actualización

Cron propuesto `17 10 * * *` (10:17 UTC, 05:17 Perú). GitHub Actions puede retrasar ejecuciones programadas. Habilitar disparo manual y registrar la última ejecución exitosa. Aplicar `concurrency` sin cancelar ejecuciones activas. Si un proveedor falla, conservar el snapshot válido y registrar el error. Los candidatos se publican después de la revisión.

### Smoke test y rollback

1. Verificar `/health/ready` dentro de la red Docker, con reintentos acotados y verificación del SHA desplegado.
2. Consultar el catálogo público y una ficha histórica a través de la web. Verificar esquema y URL de cita.
3. Ejecutar una consulta de chat controlada desde la aplicación y comprobar el estado y las referencias.
4. Verificar HTTPS público, límites de consumo y ausencia de secretos en el bundle y los logs.
5. Registrar el commit y el resultado. Ante una falla, desplegar la última versión compatible con el esquema, preservar el volumen de datos y revisar la migración. Usar cambios expand/contract y respaldar la base antes de migraciones destructivas.

## 4. Entrega académica

| Exigencia | Evidencia |
|---|---|
| RAG funcional | demo de pregunta, recuperación y respuesta citada |
| Repositorio público | URL GitHub y README con código e instalación |
| Despliegue automatizado | URL del run exitoso, SHA y cambio publicado |
| Nube pública | URL de aplicación web y backend si se puede exponer |
| Artículo por integrante | URL pública de cada artículo en Medium, Dev.to o Hashnode |
| Video de construcción <= 5 minutos | URL pública y duración comprobada |
| Telegram | enlaces de artículo y video enviados al grupo |
| ZIP | archivo con enlaces reales, no con placeholders |

### Artículo propuesto

Título: **Building AI Atlas: A Hybrid RAG Application to Explore AI Models from GPT-1 to Modern Multimodal AI**.

Estructura: problema y objetivo; arquitectura; fuentes y ETL; modelo de datos; chunking/embeddings; búsqueda híbrida y citas; evaluación frente al baseline; GitHub Actions y nube; limitaciones; enlaces al repo y demo. Cada integrante escribe su artículo con su propia contribución y evidencia; no afirmar resultados no medidos.

### Guion de video (4:50)

| Tiempo | Contenido |
|---|---|
| 0:00–0:25 | Problema, objetivo y producto |
| 0:25–1:10 | Fuentes de datos y ETL |
| 1:10–2:00 | Código, base de datos, recuperación y prompt |
| 2:00–3:30 | Demo: GPT-1, comparación imagen/video, respuesta con citas y caso sin evidencia |
| 3:30–4:20 | Pipeline CI/CD, repositorio y app pública |
| 4:20–4:50 | Resultados reales, limitaciones y enlaces |

### Archivo final `enlaces.md` (plantilla)

```markdown
# AI Atlas — Entrega
Integrante: [nombre]
Repositorio público: [URL real]
Aplicación desplegada: [URL real]
Pipeline CI/CD: [URL de ejecución exitosa]
Artículo individual: [URL pública]
Video público (duración mm:ss): [URL pública]
Fecha de verificación de enlaces: [fecha]
```

Comprimir `enlaces.md` como `AI-Atlas-Entrega.zip` después de completar campos; comprobar que no quede ningún placeholder. Enviar artículo y video al grupo Telegram según consigna. Este ZIP de entrega es diferente al ZIP de documentación de arquitectura.
