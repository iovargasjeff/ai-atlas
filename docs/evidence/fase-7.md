# Evidencia de la Fase 7

Evaluación del 7 de diciembre de 2026 sobre 100 fichas revisadas en PostgreSQL 17 y pgvector. Se indexaron 100 documentos con BGE-M3, revisión `5617a9f61b028005a4858fdac845db406aefb181`.

| Medida | Resultado |
| --- | --- |
| Recuperación híbrida y vectorial, al menos una fuente esperada dentro de 8 | 32/35 en ambas. Fallaron p7-16, p7-33 y p7-35 |
| Respuestas extractivas con todos los hechos y las URL esperadas | 35/35 |
| Abstención extractiva | 5/5 |
| Citas emitidas incluidas en las fuentes esperadas | 45/45 |
| Latencia extractiva de servicio local, sin red ni carga del encoder | p50 10 ms, p95 14 ms |

Distribución de casos con evidencia: historia 10, comparación 10, conceptos 10 y licencias 5. La prueba de recuperación mide si aparece alguna URL esperada, de modo que una comparación con dos fuentes puede contar como recuperada aunque falte una. La evaluación extractiva sí exige todas las URL y todos los textos esperados. Conservamos los fragmentos y el top-k de 8 tras observar el empate. El resultado no demuestra un beneficio para justificar un reranker.

Gemini reconoció `gemini-3.1-flash-lite` (HTTP 200 en Models). La generación en vivo interrumpió el primer par después de HTTP 503 y 3,613 s, sin estadísticas de tokens ni respuesta del baseline. Queda pendiente repetir la comparación y medir consumo. Se verificó localmente que el chat conserva las citas en modo extractivo ante HTTP 503 y que HTTP 429 sigue señalando el límite del proveedor.

Ruff, mypy, 20 pruebas con PostgreSQL real y lint y tipado de Next.js verificados. Las pruebas cubren IDs inventados, instrucciones maliciosas, entrada inválida, una clave ficticia presente en el error de upstream y límites persistentes.

Para reproducir, definir `DATABASE_URL` para un PostgreSQL de evaluación, ejecutar desde `apps/api`:

```sh
uv run --locked alembic upgrade head
uv run --locked python -m app.catalog.seed
uv run --locked --group knowledge python -m app.knowledge.cli reindex --pending
uv run --locked --group knowledge python -m app.ops.evaluate
```

Con credenciales del proveedor, añadir `--live` al último comando para hasta tres pares estratificados de RAG y baseline.

Una segunda prueba usó `gemini-3.5-flash-lite` como alternativa. RAG devolvió respuestas con evidencia válida para p7-11 y p7-21 en 1,929 s y 2,700 s, con 145 y 116 tokens totales. p7-01 excedió el tiempo de espera. El baseline sin RAG registró un timeout y dos HTTP 503. No hubo pares completos para medir una diferencia de exactitud. El entorno conserva el modelo 3.1 Flash-Lite, cuyo precio estándar de texto es menor según la [tarifa de Gemini](https://aistudio.google.com/docs/pricing#gemini-3.5-flash-lite).
