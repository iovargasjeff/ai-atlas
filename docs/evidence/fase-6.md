# Evidencia de la Fase 6

## Cobertura y procedencia

El catálogo revisado contiene 100 modelos y variantes canónicas con al menos un evento citado. Las 70 fichas nuevas proceden de repositorios oficiales consultados mediante la API pública de Hugging Face. Las referencias incluyen el SHA observado. El proceso descargó metadatos públicos, sin pesos ni texto de terceros.

| Modalidad | Fichas |
|---|---:|
| Texto | 50 |
| Imagen | 25 |
| Video | 25 |

La cobertura incluye eventos documentados de 2018 a 2026. Las fechas del campo `createdAt` se registran como creación del repositorio en el Hub. Las consultas de fecha de lanzamiento se abstienen cuando esa es la única fecha disponible.

El acceso a pesos se registró como público en 60 fichas, sujeto a autorización en 10 y desconocido en 30. Quedaron 21 licencias sin una etiqueta específica verificada. El acceso a los pesos es independiente de sus condiciones de uso. Precios y benchmarks no verificados se mantienen ausentes.

## Ingesta e índice

- Se ejecutó el ETL dos veces con un rol restringido de PostgreSQL. Se completaron 146 consultas a 73 fuentes. La primera corrida dejó 73 candidatos en revisión, la segunda agregó cero duplicados y el catálogo siguió en 100 fichas.
- BGE-M3 publicó 100 documentos sobre el catálogo actualizado. La segunda indexación publicó cero. Se volvieron a encontrar 15/15 fuentes esperadas en los primeros ocho resultados del conjunto inicial con filtro de modalidad.
- La auditoría programada conserva los reportes de GitHub Actions durante 14 días. La base de auditoría es desechable. La rama principal activa los cron y la configuración del VPS pertenece a la Fase 8.
- La primera auditoría remota registró HTTP 403 para el adaptador GitHub con acceso anónimo. El workflow usa el token efímero de Actions con permisos de lectura para ese adaptador.
- El cierre local usa las fuentes de las fichas, la API en modo extractivo y pruebas de navegador. La integración en vivo con Gemini permanece pendiente por decisión del usuario.

[Reporte por año, modalidad y acceso a pesos](cobertura-fase-6.json) · [Manifiesto de fuentes](../../data/seeds/sources.yaml) · [Auditoría programada](../../.github/workflows/ingest.yml) · [Política ETL](../FUENTES_Y_ETL.md)
