# Fuentes de conocimiento, archivos e ingesta ETL

## 1. Estrategia

No existe una API única que cubra fielmente toda la historia desde GPT-1, incluidos modelos retirados, propietarios, imagen y video. Combinar un manifiesto histórico curado con descubrimiento automatizado de modelos actuales. Los candidatos nuevos entran a staging, no se publican directamente. No confundir fecha de subida a un Hub o alta en una API con fecha original de publicación.

## 2. Fuentes y método de obtención

| Fuente | URL oficial | Archivo/dato | Obtención | Frecuencia propuesta |
|---|---|---|---|---|
| Hugging Face Hub | https://huggingface.co/docs/huggingface_hub/en/package_reference/hf_api | ModelInfo, README/model card, config.json, licencia | `HfApi.list_models` / `model_info` / `hf_hub_download` de archivos pequeños, por revisión | diaria |
| Model cards de HF | https://huggingface.co/docs/hub/model-cards | Metadata YAML, arquitectura, tareas, limitaciones y evaluación | Leer tarjeta Markdown de repositorio oficial | diaria según cambios |
| OpenRouter | https://openrouter.ai/docs/api/api-reference/models/get-models | JSON de catálogo, contexto, precios, modalidades | GET `https://openrouter.ai/api/v1/models`; usar endpoints de modalidad documentados cuando proceda | diaria |
| OpenRouter imagen | https://openrouter.ai/docs/api/api-reference/images/list-image-models | JSON de modelos de generación de imagen disponibles | GET `https://openrouter.ai/api/v1/images/models` | diaria |
| OpenRouter video | https://openrouter.ai/docs/guides/overview/multimodal/video-generation | Catálogo de video y condiciones de inferencia | Consultar documentación de listado de video vigente antes de activar el adaptador | diaria |
| Artificial Analysis | https://artificialanalysis.ai/data-api/docs | Benchmarks, precios, velocidad, comparativas de imagen/video | API con `x-api-key`; activar solo los endpoints permitidos por plan y términos | semanal, opcional |
| arXiv | https://info.arxiv.org/help/api/index.html | Atom: título, abstract, autores, versiones, identificadores; PDF solo si autorizado | API por IDs exactos del manifiesto; descargar por licencia y necesidad | al agregar modelos |
| GitHub REST | https://docs.github.com/en/rest | README, releases, licencias, revisiones del código | API de repositorios oficiales; SHA y ETag, sin clonar todo | semanal |
| Fabricantes | URLs de la sección 3 | Anuncios, system cards, reportes técnicos y páginas de precios | HTML/PDF cuando términos y permisos lo permitan; si no, ficha propia con enlace y revisión manual | semanal |
| OSI | https://opensource.org/ai/open-source-ai-definition | Criterio de apertura de sistemas de IA | Referencia para clasificación humana | si cambia definición |

OpenRouter es un distribuidor: sus precios no necesariamente coinciden con los del fabricante y su catálogo no es histórico ni exhaustivo. Artificial Analysis es enriquecimiento opcional: no bloquear el MVP si la API o redistribución no está disponible. La documentación oficial permite conocer los endpoints, pero no concede automáticamente derechos para republicar el corpus.

### Ejemplos de consulta (desarrollo, no ejecutados)

```bash
curl -fsS 'https://huggingface.co/api/models?author=deepseek-ai&limit=20'
curl -fsS 'https://openrouter.ai/api/v1/models'
curl -fsS 'https://openrouter.ai/api/v1/images/models'
# Solo con clave y autorización para el uso previsto:
curl -fsS -H "x-api-key: $AA_API_KEY" 'https://artificialanalysis.ai/api/v2/language/models'
```

Verificar la versión vigente de Artificial Analysis, acceso y ruta exacta según documentación y plan antes de integrar; si responde 401/403, desactivar enriquecimiento y registrar el motivo. No tratar ejemplos como prueba de conectividad.

## 3. Semillas históricas y fuentes oficiales iniciales

Los enlaces de esta tabla son puntos de partida, no un dataset ya descargado. Para publicar cada versión, registrar un anuncio o reporte específico y evidencia de fecha, licencia y atributos. Las páginas generales ayudan a descubrir variantes pero no bastan para fecharlas.

| Familia o modelo candidato | Fuente inicial | Tipo |
|---|---|---|
| GPT-1 (2018) | https://openai.com/index/language-unsupervised/ | anuncio original |
| GPT-2, GPT-3, GPT-4, generaciones posteriores | https://openai.com/research/ | índice de investigación; localizar anuncio individual |
| DALL-E | https://openai.com/index/dall-e/ | anuncio original |
| Sora | https://openai.com/index/sora/ | anuncio de investigación; no confundir con disponibilidad pública |
| Gemini | https://deepmind.google/models/gemini/ | familia |
| Imagen, Veo y Gemini Image | https://deepmind.google/models/model-cards/ | tarjetas de modelos específicos |
| Claude | https://www.anthropic.com/news | índice de publicaciones; seleccionar versiones |
| DeepSeek-R1 y distill | https://github.com/deepseek-ai/DeepSeek-R1 | repositorio oficial |
| Llama | https://huggingface.co/meta-llama | organización oficial |
| Qwen y Qwen Coder | https://huggingface.co/Qwen | organización oficial |
| Mistral | https://huggingface.co/mistralai | organización oficial |
| Stable Diffusion | https://huggingface.co/stabilityai | organización oficial |
| FLUX.1 | https://github.com/black-forest-labs/flux | repositorio oficial, variantes y licencias |
| Wan | https://huggingface.co/Wan-AI | organización a validar en ingesta |
| HunyuanVideo | https://huggingface.co/tencent | organización a validar en ingesta |
| Midjourney | https://docs.midjourney.com/ | documentación; capturar versión exacta |
| Runway | https://runwayml.com/ | sitio oficial; buscar anuncios individuales |
| Kling | sitio oficial a localizar y validar | no ingerir hasta verificar dominio y permiso |

Agregar BERT, T5, modelos de difusión y CogVideoX si existe evidencia suficiente. Seleccionar 15 modelos representativos para primera integración, ampliar a 30 y finalmente 100. Mantener diversidad por modalidad, año y disponibilidad; evitar inflar el total contando aliases de una misma versión.

### Manifiesto propuesto: `data/seeds/sources.yaml`

```yaml
schema_version: 1
sources:
  - id: openai-gpt1-announcement
    publisher: OpenAI
    model_slug: openai/gpt-1
    url: https://openai.com/index/language-unsupervised/
    kind: official_announcement
    adapter: manual_reviewed_html
    content_policy: pending_review
    enabled: false
  - id: deepseek-r1-card
    publisher: DeepSeek
    model_slug: deepseek/deepseek-r1
    kind: model_card
    adapter: huggingface
    repo_id: deepseek-ai/DeepSeek-R1
    filename: README.md
    content_policy: pending_review
    enabled: false
  - id: openrouter-catalog
    publisher: OpenRouter
    kind: provider_catalog
    adapter: openrouter
    url: https://openrouter.ai/api/v1/models
    content_policy: pending_review
    enabled: false
```

El estado inicial `pending_review` y `enabled: false` es intencional. Tras verificar términos, permisos y alcance, cambiar a `metadata_only`, `summary_only` o `full_text_allowed`, registrar fecha y responsable, y habilitar la fuente. Las fichas redactadas por el equipo pueden incluirse con citas cuando sea lícito; no copiar artículos completos ni asumir que toda publicación pública se puede redistribuir. Una fuente sin permiso de almacenamiento de texto no debe guardar texto ni embeddings de ese texto. Ante incertidumbre, solo enlace y metadatos autorizados.

## 4. Archivos y almacenamiento

```text
data/
  seeds/sources.yaml          # fuentes y permisos
  seeds/models.yaml           # entidades/alias históricos curados
  raw/{source_id}/{hash}.json # descarga original autorizada, caché privada
  normalized/models.jsonl     # atributos candidatos normalizados
  normalized/documents.jsonl  # metadatos y texto autorizado
  quarantine/                # conflictos/rechazos y motivo
  eval/questions.jsonl        # conjunto de evaluación propio
```

En producción guardar raw permitido en bucket privado (si es necesario), con hash y versión; mantener índices y metadatos en PostgreSQL. Nunca descargar `.safetensors`, checkpoints, archivos de entrenamiento, imágenes o videos masivos: este RAG utiliza documentación textual sobre modelos. Para PDF solo extraer texto con páginas; si no hay texto legible, marcar para revisión manual. No automatizar OCR en el MVP. Registrar revisiones, evitar archivos de tamaño superior al límite configurado y respetar robots, términos y límites de API.

## 5. Pipeline ETL

```mermaid
flowchart TD
  A[Manifiesto de fuentes habilitadas] --> B[Extract: API o archivo permitido]
  B --> C[Hash, version y fecha de captura]
  C --> D[Transform: parsear y normalizar]
  D --> E[Validar tipos, unidades y procedencia]
  E --> F{Conflicto o entidad nueva?}
  F -->|Si| Q[Staging y revision humana]
  Q -->|Aprobada| G[Upsert transaccional]
  F -->|No| G
  G --> H[Versionar documentos y generar chunks]
  H --> I[Embedding e indices]
  I --> J[Publicar revision completa]
  B -->|Error| K[Log, retry limitado y ultimo estado valido]
```

- Extract: HTTP timeout 20 s, límite de tamaño inicial 10 MB/documento, backoff con jitter y respeto de `Retry-After`; paginar y guardar cursor. Usar ETag y `If-Modified-Since` si aplica. arXiv: seguir sus límites y términos vigentes, usar lotes pequeños.
- Transform: UTF-8, fechas ISO 8601 y precisión (día/mes/año), parámetros numéricos sin asumir unidad, modalidad múltiple, moneda/unidad y proveedor de precio, alias normalizados y licencia original. Los desconocidos son `null`, no cero ni estimación.
- Deduplicar: identidad canónica de organización + familia + versión + variante; separar alias de proveedor, no fusionar distill con modelo base. Usar huella de documento y revisión para impedir reindexación innecesaria.
- Validar: esquemas Pydantic, fuentes por atributo, política de contenido, fechas coherentes y métricas comparables. Conflictos de licencia/fecha/identidad requieren revisión. Una fuente secundaria nunca reemplaza silenciosamente una afirmación primaria.
- Load: staging, transacción de atributos e historial, estado de revisión del documento (`pending`, `indexed`, `published`, `rejected`). Publicar solo cuando el embedding y la evidencia estén completos; conservar revisión previa ante fallo.
- Repetición: segunda ingesta idéntica no agrega modelos, chunks ni observaciones duplicadas. Registrar `run_id`, conteos, errores por fuente y timestamps.

## 6. Prioridad y actualización

1. Anuncio oficial, paper original y licencia específica de la versión.
2. Model card oficial/repo del autor, documentación del proveedor para su propio precio.
3. Agregadores y evaluadores para mediciones independientes, con metodología.
4. Otros artículos solo como candidatos, no para sustituir evidencia primaria.

Registrar fecha del hecho por separado de publicación/captura, e historial de precios y benchmarks. Si una fuente deja de publicar un modelo, marcar disponibilidad según evidencia, no borrar historia. Mostrar fecha de corte en UI. Tarea diaria de detección, semanal de enriquecimiento y revisión manual de conflictos; no declarar una actualización exitosa si falló una fuente crítica.

Las fichas añadidas en la Fase 6 se limitan a identificadores de repositorios oficiales revisados. El evento `hub_registered` conserva el día UTC del campo `createdAt` de Hugging Face. El catálogo lo muestra como registro del repositorio y el chat exige otro evento para responder por la fecha de lanzamiento. Se conserva el SHA observado y el enlace a esa revisión. Los permisos de acceso a pesos y la etiqueta de licencia son observaciones separadas. Una licencia `other` sin nombre específico queda sin verificar.

La auditoría de GitHub conserva 14 días de reportes y listados de candidatos sin payloads. Su PostgreSQL es desechable. La publicación exige una ficha revisada y los conectores solo registran candidatos. Las fuentes habilitadas para esta auditoría conservan metadatos públicos y resúmenes propios sin copiar documentos completos. El catálogo de producción y sus políticas de retención persistente se habilitan en el VPS en la Fase 8.

## 7. CLI objetivo

```bash
python -m app.ingestion.cli discover --source huggingface --organization deepseek-ai --limit 30
python -m app.ingestion.cli run --manifest data/seeds/sources.yaml --dry-run
python -m app.ingestion.cli run --manifest data/seeds/sources.yaml
python -m app.ingestion.cli review --list
python -m app.ingestion.cli approve --candidate-id <id> --model-slug <slug-curado>
python -m app.knowledge.cli reindex --pending
```

Los comandos de ingesta se ejecutan desde `apps/api` tras aplicar las migraciones. Allí el manifiesto por defecto es `../../data/seeds/sources.yaml`. `--dry-run` lista las fuentes habilitadas sin red, escrituras ni embeddings. Las observaciones de proveedor quedan como candidatos y la publicación exige una ficha curada del manifiesto. Para reindexar con uv, agrega el grupo `--group knowledge`. El índice inicial utiliza los resúmenes propios ya aprobados y conserva el enlace a la fuente primaria.
