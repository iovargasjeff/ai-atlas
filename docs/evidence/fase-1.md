# Evidencia de la Fase 1

El catálogo se probó con PostgreSQL 17 y pgvector 0.8.2 en un contenedor temporal. Pasaron seis pruebas, incluida la integración PostgreSQL, así como Ruff y mypy.

- Alembic aplicó el esquema en una base vacía. También se probó desinstalarlo y reconstruirlo en esa base temporal.
- Se cargaron 15 fichas con fuente primaria, cinco de texto, cinco de imagen y cinco de video. La segunda carga preservó los recuentos de modelos, hechos y eventos.
- La prueba verificó la fuente del resumen de GPT-1, la separación de las variantes FLUX.1 dev y schnell y el rechazo de eventos sin una fuente registrada.
- Se conservó la distinción entre anuncio, publicación del artículo y lanzamiento. Las licencias sin evidencia suficiente quedan como `null`. Las tablas de precios y benchmarks quedaron vacías.

[Manifiesto de modelos](../../data/seeds/models.yaml) · [Fuentes revisadas](../../data/seeds/sources.yaml)
