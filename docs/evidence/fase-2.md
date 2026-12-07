# Evidencia de la Fase 2

- Se cargaron 30 fichas curadas con citas y variantes explícitas, diez por modalidad de salida principal. Los resúmenes son redacción propia a partir de fuentes primarias y los valores desconocidos se conservan como `null`.
- El `dry-run` listó GitHub, Hugging Face y OpenRouter. La primera ingesta real agregó tres candidatos. La segunda terminó con éxito y agregó cero candidatos. Las observaciones quedaron en revisión.
- Pasaron diez pruebas, Ruff y mypy. Los casos simulados cubrieron 429, 403, timeouts, redirecciones, cambios de esquema y duplicados. Un fallo registrado conservó los modelos y el candidato existente.
- Se corrigió la separación de párrafos Markdown con finales de línea de Windows. arXiv permanece disponible por ID específico y deshabilitado en el manifiesto. Artificial Analysis queda pendiente de autorización.

[Manifiesto](../../data/seeds/sources.yaml) · [CLI](../FUENTES_Y_ETL.md#7-cli-objetivo)
