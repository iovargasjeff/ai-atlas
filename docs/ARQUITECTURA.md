# AI Atlas — Arquitectura y plan de implementación

**Estado:** especificación técnica con una base local de Fase 0.

**Fecha:** 6 de diciembre de 2026  
**Alcance:** modelos de IA desde GPT-1 (2018), incluyendo texto, imagen y video; modelos propietarios, pesos abiertos y sistemas abiertos.

## 1. Objetivo del producto

Construir una enciclopedia consultable de modelos de IA, con catálogo, línea de tiempo, comparaciones y un asistente RAG que responda con evidencia trazable. El sistema no ejecuta los modelos catalogados ni genera imágenes o videos con ellos: recupera y explica información técnica acerca de ellos. El LLM generador es un componente independiente del catálogo.

El MVP tendrá 100 modelos/versiones canónicas como meta (50 texto, 25 imagen, 25 video, ajustable según disponibilidad de evidencia), con cobertura histórica desde 2018. No se promete exhaustividad ni datos en tiempo real. Las modalidades de audio, 3D y robótica quedan para una segunda etapa. La interfaz inicial será en español y admitirá consultas en inglés.

### Requisitos funcionales

- RF01. Buscar por nombre, alias, organización, modalidad, fecha y tipo de apertura.
- RF02. Visualizar ficha, variantes, eventos históricos y fuentes de cada modelo.
- RF03. Comparar de dos a cuatro modelos con métricas y unidades compatibles.
- RF04. Consultar en lenguaje natural y obtener referencias verificables; abstenerse ante falta de evidencia.
- RF05. Ingerir fuentes mediante adaptadores idempotentes; revisar nuevas entidades o conflictos.
- RF06. Actualizar datos variables de forma programada y conservar historial.
- RF07. Desplegar automáticamente después de pruebas; publicar repositorio, artículo y video.

### Fuera del MVP

Autenticación de usuarios finales, ejecución de modelos catalogados, entrenamiento, scraping masivo, agentes autónomos, pagos y recomendaciones garantizadas de hardware. No crear microservicios por cada proveedor ni descargar pesos de todos los modelos.

## 2. Decisiones de arquitectura

| Capa | Tecnología | Razón |
|---|---|---|
| Web | Next.js, TypeScript, Tailwind CSS, shadcn/ui | UI modular, catálogo y chat |
| API | Python 3.12, FastAPI, Pydantic, SQLAlchemy | ETL, recuperación y contratos tipados |
| Persistencia | PostgreSQL + pgvector (Supabase) | Datos relacionales, búsqueda textual y vectorial en una base |
| Migraciones | Alembic + SQL explícito para índices/extensiones | Versionado reproducible |
| Embeddings | BAAI/bge-m3 (dense, 1024 dimensiones) con sentence-transformers | Recuperación multilingüe; revisar licencia y fijar revisión |
| LLM | Gemini API mediante interfaz `LLMProvider` | Generación desacoplada; modelo configurable, sin nombre hardcodeado |
| Extracción | httpx, huggingface_hub, BeautifulSoup, PyMuPDF, feedparser | APIs, HTML permitido, PDF con texto y Atom |
| Calidad | pytest, Ruff, mypy; Vitest, ESLint, Playwright | Validar datos, RAG, UI y contratos |
| Operación | Docker Compose, GitHub Actions | Entorno local y automatización |
| Nube | Vercel (web), Hugging Face Docker Space (API), Supabase (DB/Storage) | Servicios gestionados, sujetos a cuotas y plan |

**Estilo:** monorepo, monolito modular en backend, organizado por vertical slices con dependencias hacia el dominio. No se requiere LangChain: implementar recuperación, fusión y citas explícitamente para poder explicarlas en el artículo. Usar puertos/adaptadores solo donde hay intercambio real (fuentes, embeddings, LLM, repositorios). No sobreingeniería.

## 3. Arquitectura lógica

```mermaid
flowchart LR
  S[Fuentes oficiales y APIs] --> I[Adaptadores de ingesta]
  I --> V[Validacion, deduplicacion y revision]
  V --> M[(PostgreSQL: catalogo e historial)]
  V --> D[Documentos permitidos y fragmentos]
  D --> E[Embeddings BGE-M3]
  E --> P[(pgvector + texto completo)]
  U[Usuario] --> W[Next.js]
  W --> A[FastAPI]
  A --> M
  A --> R[Motor RAG hibrido]
  R --> M
  R --> P
  R --> L[LLM Gemini]
  L --> R
  R --> A
  A --> W
```

**Dos rutas de conocimiento:** SQL para atributos exactos y series temporales; recuperación híbrida (texto completo + vectores) para documentación no estructurada. El motor combina ambas y valida citas antes de responder. No se concede al LLM permiso para ejecutar SQL arbitrario.

### Módulos y responsabilidades

| Módulo backend | Responsabilidad |
|---|---|
| `catalog` | Modelos, variantes, taxonomía, licencias, eventos y búsqueda estructurada |
| `sources` | Registro de fuentes, políticas de uso, adaptadores, revisiones de procedencia |
| `ingestion` | Extracción, normalización, deduplicación, validación, staging y publicación |
| `knowledge` | Documentos, chunks, embeddings, índice textual y vectorial |
| `rag` | Intención, filtros, recuperación, fusión, generación y verificación de citas |
| `comparisons` | Comparaciones tipadas, unidades y métricas históricas |
| `ops` | Health checks, ejecuciones ETL, métricas y diagnóstico |

## 4. Estructura del repositorio

```text
ai-atlas/
├── README.md
├── LICENSE
├── .env.example
├── .gitignore
├── compose.yaml
├── docs/
│   ├── ARQUITECTURA.md
│   ├── FUENTES_Y_ETL.md
│   ├── MODELO_DATOS_Y_RAG.md
│   ├── FASES_DESARROLLO.md
│   ├── DESPLIEGUE_Y_ENTREGA.md
│   ├── adr/                     # decisiones futuras
│   └── evidence/                # métricas, capturas, resultados de pruebas
├── apps/
│   ├── web/
│   │   ├── src/app/              # rutas: /, /models, /timeline, /compare, /chat
│   │   ├── src/features/         # módulos de interfaz por funcionalidad
│   │   ├── src/components/       # UI reutilizable
│   │   ├── src/lib/              # cliente API y utilidades
│   │   └── tests/
│   └── api/
│       ├── app/
│       │   ├── main.py
│       │   ├── core/             # config, db, errores, logging
│       │   ├── catalog/
│       │   ├── sources/
│       │   ├── ingestion/
│       │   ├── knowledge/
│       │   ├── rag/
│       │   ├── comparisons/
│       │   └── ops/
│       ├── migrations/
│       ├── tests/
│       ├── pyproject.toml
│       ├── Dockerfile
│       └── README.space.md      # metadata de Docker Space
├── data/
│   ├── seeds/                   # manifiestos versionados, datos propios permitidos
│   ├── raw/                     # caché local no versionada
│   ├── normalized/              # JSONL intermedio no versionado por defecto
│   ├── quarantine/              # conflictos y datos inválidos (no versionar)
│   └── eval/                    # preguntas, respuestas esperadas y fuentes
├── scripts/                     # comandos de desarrollo, bootstrap y smoke tests
├── infra/                       # configuración de despliegue y SQL operativo
└── .github/workflows/           # ci.yml, deploy.yml, ingest.yml
```

La estructura muestra el objetivo del monorepo. Sus módulos se implementan por fase. `docs/` contiene especificaciones y evidencia de desarrollo. Las fuentes externas para el corpus RAG se obtienen en `data/` o Storage privado según sus permisos. No versionar credenciales, binarios pesados, corpus restringidos ni dumps.

Cada slice puede empezar con `router.py`, `schemas.py`, `service.py`, `repository.py`; añadir `domain.py` y adaptadores solo si resulta necesario. El frontend nunca consulta directamente tablas sensibles ni conoce las claves de Gemini o de administración de Supabase.

## 5. Contrato de API inicial

| Método y ruta | Propósito |
|---|---|
| GET `/health/live` | Proceso activo |
| GET `/health/ready` | DB y configuración listas; sin llamada pagada al LLM |
| GET `/v1/models` | Paginación, q, modalidad, organización, apertura, año, orden |
| GET `/v1/models/{slug}` | Ficha, variantes, fuentes y eventos |
| GET `/v1/timeline` | Eventos filtrables desde 2018 |
| POST `/v1/compare` | IDs de modelos, métricas, fecha de corte opcional |
| POST `/v1/chat` | Pregunta, filtros, idioma y fecha de corte opcionales |
| GET `/v1/sources/{id}` | Metadatos públicos de una referencia |

Los comandos de ingesta se ejecutan desde CLI de administración, nunca a través de un endpoint público. FastAPI publica OpenAPI; generar tipos TypeScript o mantener pruebas de contrato. Las respuestas con error tendrán `code`, `message`, `request_id`; paginación limitada a 100 filas. La UI deberá mostrar estados vacíos y errores de proveedor de manera explícita.

## 6. Seguridad y operación

- HTTPS, validación de entradas, CORS limitado y autenticación de servicio si Next.js actúa como proxy; no confiar en CORS como mecanismo de autenticación. Endpoint público de chat con cuotas por usuario/IP y límite global persistente; devolver 429 al exceder.
- Limitar pregunta a 2.000 caracteres y salida a un presupuesto configurable; establecer timeouts, concurrencia y reintentos acotados. No registrar preguntas completas ni secretos.
- URLs de ingesta controladas por manifiesto: bloquear IP privadas, loopback, metadata cloud, redirecciones inseguras y archivos excesivos. Los documentos son datos no confiables; ignorar instrucciones incrustadas en ellos.
- Roles de DB de solo lectura para API y de escritura para ETL; migraciones con credenciales separadas. RLS o esquema privado, sin permisos anónimos innecesarios. No exponer service role al cliente.
- Versionar modelo de embeddings, dimensión y prompt. Reindexar antes de cambiar de embedding; nunca mezclar vectores incompatibles.
- Trazabilidad: `request_id`, versión del índice, modelo LLM, latencia, tokens y fuentes. Medir cobertura, errores de ingesta y frescura por proveedor.

## 7. Cómo empezar

1. Leer [FUENTES_Y_ETL.md](FUENTES_Y_ETL.md) para definir el corpus, sus permisos y manifiestos.
2. Implementar el esquema y la recuperación según [MODELO_DATOS_Y_RAG.md](MODELO_DATOS_Y_RAG.md).
3. Ejecutar las etapas de [FASES_DESARROLLO.md](FASES_DESARROLLO.md) en orden; marcar una fase solo con evidencia.
4. Aplicar [DESPLIEGUE_Y_ENTREGA.md](DESPLIEGUE_Y_ENTREGA.md) para nube, CI/CD, artículo, video y ZIP de enlaces.

**Decisión de alcance:** no se ha escogido un modelo Gemini concreto, plan de hosting ni presupuesto; deberán confirmarse según cuotas, términos y disponibilidad antes de producción. El objetivo de 100 modelos es una meta de proyecto, no un dataset descargado ni una cobertura validada.
