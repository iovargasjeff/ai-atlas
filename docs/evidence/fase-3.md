# Evidencia de la Fase 3

## Indexación y recuperación

Se probó PostgreSQL 17 con pgvector 0.8.2 desde una base temporal vacía. BGE-M3 se ejecutó en CPU con Sentence Transformers 6.3.0 y la revisión oficial `5617a9f61b028005a4858fdac845db406aefb181`.

| Comprobación | Resultado |
|---|---|
| Primera indexación | 30 documentos publicados y 30 fragmentos. |
| Verificación en PostgreSQL | 1024 dimensiones en todos los vectores y una sola versión de embedding. |
| Segunda indexación con `--pending` | 0 documentos nuevos. |
| Recall@8 con filtro de modalidad | 15/15 preguntas con al menos una fuente esperada entre los primeros ocho resultados. Incluye GPT-1, SDXL y Sora. |
| Pruebas de integración | 12 pruebas en verde. Se verifican los filtros y la exclusión persistente de documentos rechazados con un encoder de prueba sobre PostgreSQL real. |

El resultado de recall corresponde al corpus de 30 resúmenes curados y a estas 15 preguntas. Las comparaciones con baselines, la evaluación ampliada y las mediciones de latencia quedan para la Fase 7. [Preguntas y fuentes esperadas](../../data/eval/questions.jsonl) · [Revisión del modelo](https://huggingface.co/BAAI/bge-m3/tree/5617a9f61b028005a4858fdac845db406aefb181)

## Reproducción

Desde `apps/api`, con `DATABASE_URL` apuntando a una base local de pruebas:

```sh
uv run --locked alembic upgrade head
uv run --locked python -m app.catalog.seed
uv run --locked --group knowledge python -m app.knowledge.cli reindex --pending
uv run --locked --group knowledge python -m app.knowledge.cli evaluate
```

La primera carga requirió descargar aproximadamente 2.27 GB de pesos y disponer de memoria adicional para la inferencia. Los pesos se almacenaron en la caché de Hugging Face fuera del repositorio.
