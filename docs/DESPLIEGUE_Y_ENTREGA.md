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

La configuración `compose.production.yaml` publica Next.js en [AI Atlas](https://ai-atlas.azca.click). Cloudflare dirige el subdominio al VPS y Traefik de Dokploy gestiona el certificado de Let's Encrypt para `web` en el puerto interno 3000. FastAPI y PostgreSQL usan redes Docker sin puertos publicados. Los accesos del navegador a catálogo y fichas pasan por Next.js, y el chat y la comparación usan el proxy server-side.

El servicio `bootstrap` aplica las migraciones y siembra el catálogo con el rol propietario antes de habilitar FastAPI. La API lee el catálogo y escribe únicamente en la tabla de cuota. El rol de ingesta registra resultados y candidatos para revisión. Los volúmenes de PostgreSQL, copias e ingesta persisten entre despliegues. Las semillas se copian a la imagen durante el build. [Docker Compose en Dokploy](https://docs.dokploy.com/docs/core/docker-compose) · [Dominios](https://docs.dokploy.com/docs/core/docker-compose/domains)

La primera configuración de producción usa recuperación SQL y textual. La evaluación de recuperación híbrida usa BGE-M3 local con revisión fija. El ajuste se eligió para evitar cargar el modelo vectorial y sus dependencias en el mismo VPS compartido antes de medirlo bajo carga.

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
| ATLAS_API_URL | Servidor web, `http://api:7860` en desarrollo y `http://atlas-api:7860` en producción | No |
| ATLAS_SERVICE_TOKEN | Servidor web y API | Sí |
| DOKPLOY_DEPLOY_HOOK | Entorno protegido `production` de GitHub Actions | Sí |
| APP_ENV / LOG_LEVEL / CHAT_DAILY_LIMIT | API | No |

En desarrollo, completar solo `GEMINI_API_KEY=` en el `.env` de la raíz. La plantilla deja la clave vacía y fija `gemini-3.1-flash-lite` como modelo local. El límite diario por defecto de la aplicación es 20 consultas y la cuota efectiva del proveedor depende del proyecto. En producción, guardar la clave y las credenciales de aplicación en **Environment** del servicio de Dokploy. Compose declara qué variables recibe cada contenedor. `GEMINI_API_KEY` se pasa solo a FastAPI y las variables `NEXT_PUBLIC_*` se reservan para configuración pública. [Precios de Gemini](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.1-flash-lite) · [Variables de Compose en Dokploy](https://docs.dokploy.com/docs/core/docker-compose#environment)

## 3. Workflows y controles de despliegue

| Workflow | Trigger | Pasos y gates |
|---|---|---|
| `ci.yml` | PR y push a `main` | Lint, tipado, pruebas API y navegador, build de ambos Compose, migraciones y restauración de la copia. |
| `deploy.yml` | CI exitoso de `main` | Ejecutar las migraciones aprobadas, desplegar el Compose en Dokploy, verificar servicios y registrar SHA y URL pública. |
| `ingest.yml` | Cambios de fuentes en PR, schedule y `workflow_dispatch` | Auditar conectores con una base temporal y un rol ETL restringido, publicar informes y preparar revisión semanal. Dokploy ejecuta la ingesta persistente con el rol dedicado. |

`main` exige el check `verify`. Tras CI exitoso, GitHub Actions promociona el árbol exacto a `deploy/production` y añade el SHA original a `infra/release.env`. El workflow activa un webhook limitado al Compose de AI Atlas. Dokploy lee solo la rama de promoción. El paso de verificación comprueba el SHA, la ficha de GPT-1 y la portada por HTTPS. El estado queda en GitHub Deployments y en los badges del README. El encabezado de la web muestra el SHA abreviado junto al enlace a GitHub. [Despliegue automatizado en Dokploy](https://docs.dokploy.com/docs/core/auto-deploy)

### Ingesta y copias

Dokploy programa la ingesta a las 05:17 de Lima. Conserva los candidatos para su revisión. El CI de ingesta audita los conectores en una base temporal. Un fallo de un proveedor conserva el catálogo publicado.

Dokploy programa copias diarias a las 03:25 de Lima y prueba la restauración los lunes a las 03:55. `atlas-backup backup` guarda un volcado PostgreSQL de formato personalizado y retiene 14 días. `atlas-backup verify` restaura la última copia en una base temporal y verifica que contenga fichas. El volumen `backups` permanece en el mismo VPS. La restauración protege frente a errores de datos y el respaldo ante pérdida del servidor requiere un destino externo.

### Verificación y rollback

- [/api/health](https://ai-atlas.azca.click/api/health) devuelve estado, número de fichas y SHA. El navegador accede a la web mediante HTTPS.
- Si falla la verificación, el pipeline intenta volver al último SHA saludable que observó al iniciar. La ejecución original queda marcada como fallida.
- Para probar o ejecutar una restauración de la aplicación desde GitHub, abrir **Actions → Producción → Run workflow** en `main` e indicar `restore_sha` de una promoción anterior que pasó CI. Ejecutar el workflow de nuevo sin SHA para publicar el último `main` con CI verde.
- El rollback conserva PostgreSQL y no revierte las migraciones. Usar cambios compatibles hacia atrás y respaldar antes de modificar el esquema de forma destructiva.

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
