# Infraestructura, CI/CD y entrega académica

## 1. Infraestructura propuesta

```mermaid
flowchart LR
  USER[Navegador publico] -->|HTTPS| WEB[Vercel: Next.js]
  WEB -->|HTTPS + credencial de servicio| API[Hugging Face Docker Space: FastAPI]
  API -->|TLS, rol lectura| DB[(Supabase PostgreSQL + pgvector)]
  API -->|HTTPS| LLM[Gemini API]
  GH[GitHub: repo publico] --> CI[GitHub Actions: CI y CD]
  CI --> WEB
  CI --> API
  CI -->|migraciones autorizadas| DB
  JOB[GitHub Actions: ETL programado] --> SRC[Fuentes autorizadas]
  JOB -->|TLS, rol escritura| DB
  JOB --> ST[Storage privado si necesario]
```

Preferir solicitudes web a un proxy server-side de Next.js (`/api/atlas/...`) con rutas permitidas y validación del usuario/límites. Guardar credencial de servicio únicamente en Vercel y HF. Si el backend Space es público, bloquear endpoints de pago sin esa credencial y mantener catálogo/health según diseño. El proxy aplica límites de uso globales y por cliente (almacén persistente, no memoria de función). No implementar proxy abierto que reenvíe cualquier URL/ruta. Verificar latencias, límites de ejecución y cold starts reales; no garantizar hosting gratuito.

### Alternativa de despliegue

Si Hugging Face Docker Spaces requiere un plan no disponible o no alcanza memoria/CPU para BGE-M3, usar un servicio Docker gestionado (por ejemplo Cloud Run), manteniendo Vercel/Supabase y el mismo contrato. Verificar costo, autenticación, cuotas y región antes de elegir. Otra opción es un proveedor de embeddings compatible, pero obliga a cambiar versión del índice y reindexar toda la colección. Nunca mezclar embeddings de modelos distintos. El requisito académico solo necesita una publicación en nube/SaaS pública, no tres proveedores específicos.

## 2. Variables de entorno propuestas

| Variable | Componente | Secreto |
|---|---|---|
| DATABASE_URL | API, rol restringido | Sí |
| ETL_DATABASE_URL | CI de ingesta | Sí |
| MIGRATION_DATABASE_URL | CI de migraciones protegido | Sí |
| GEMINI_API_KEY | API | Sí |
| GEMINI_MODEL | API | No |
| EMBEDDING_MODEL / EMBEDDING_REVISION | API y ETL | No |
| HF_TOKEN | CI y ETL si necesario, permisos mínimos | Sí |
| OPENROUTER_API_KEY / AA_API_KEY / GITHUB_TOKEN | ETL según proveedor | Sí |
| ATLAS_API_URL | web servidor | No |
| ATLAS_SERVICE_TOKEN | web servidor y API | Sí |
| VERCEL_TOKEN / VERCEL_ORG_ID / VERCEL_PROJECT_ID | CI si deploy por CLI | proteger token y configuración |
| APP_ENV / LOG_LEVEL / CHAT_DAILY_LIMIT | API | No |

Usar `.env.example` solo con claves vacías, no valores reales; evitar prefijo `NEXT_PUBLIC_` en cualquier secreto. Configurar secretos en GitHub Actions, Vercel y Space Settings. No utilizar tokens personales con acceso a todos los repositorios si existen alternativas de alcance mínimo. Rotar si se filtran. DB con TLS, credenciales por rol y conexión/pool compatible con runtime.

## 3. Workflows y controles de despliegue

| Workflow | Trigger | Pasos y gates |
|---|---|---|
| `ci.yml` | PR y push a main | lint, typecheck, pruebas unitarias/integración, migraciones en DB temporal, build web/API; sin claves de producción en PR externos |
| `deploy.yml` | CI exitoso de main (o reusable job `needs: ci`) | aprobar migraciones sensibles, publicar API y esperar readiness, publicar web, smoke test público, guardar SHA/URLs |
| `ingest.yml` | schedule y workflow_dispatch | validar manifiesto, lock de concurrencia, ETL, indexar, validar snapshot, publicar y generar reporte |

Configurar branch protection y evitar despliegues dobles: para el flujo recomendado, usar Vercel CLI en el job de despliegue y desactivar despliegue de producción automático directo por Git si causara duplicidad. Alternativamente usar la integración Git con main protegido y gates verificados; no asegurar que CI bloquea despliegues Git automáticos sin configurarlo.

Para Hugging Face, el Space espera archivos de aplicación Docker en la raíz. Desde el monorepo empaquetar **solo** `apps/api/` y los recursos permitidos necesarios en un directorio temporal; copiar `README.space.md` como `README.md` con metadata YAML, `sdk: docker`, `app_port: 7860`. Construir Dockerfile con arranque `uvicorn app.main:app --host 0.0.0.0 --port 7860`. No asumir que sincronizar la raíz del monorepo funcionará. Subir paquete mediante SDK oficial o `huggingface/hub-sync` cuando su configuración de subdirectorio lo permita. El encoder se descarga/precarga con revisión fija; probar memoria y arranque. Incluir un archivo de versión generado con SHA Git para verificar el despliegue real.

Para Vercel, raíz `apps/web`, build con lockfile, `ATLAS_API_URL` como variable server-side. Configurar URLs públicas verificadas en smoke tests. Referencias:

- https://huggingface.co/docs/hub/spaces-github-actions
- https://huggingface.co/docs/hub/spaces-sdks-docker
- https://huggingface.co/docs/hub/spaces-overview
- https://vercel.com/docs/monorepos
- https://vercel.com/docs/deployments
- https://supabase.com/docs/guides/ai/hybrid-search
- https://ai.google.dev/gemini-api/docs

### Programación de actualización

Cron propuesto `17 10 * * *` (10:17 UTC, 05:17 Perú). GitHub Actions puede retrasar ejecuciones programadas; habilitar disparo manual y monitorear última ejecución exitosa. Aplicar `concurrency` con cancelación desactivada para no interrumpir transacciones. Si un proveedor no responde, reportar error y conservar datos previos. No publicar candidatos nuevos sin aprobación.

### Smoke test y rollback

1. Verificar `/health/ready` con reintentos acotados y versión esperada.
2. Consultar catálogo y una ficha histórica; verificar esquema y cita URL.
3. Ejecutar una consulta de chat controlada desde la aplicación, comprobar estado y referencias.
4. Verificar URL pública sin login, límite de consumo y ausencia de secretos en bundle/logs.
5. Registrar commit y resultado; si falla, restaurar última versión válida del API/web y revisar compatibilidad de migraciones. Preferir migraciones expand/contract, backups antes de cambios destructivos; no hacer rollback destructivo de DB automáticamente.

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
