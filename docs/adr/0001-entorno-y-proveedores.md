# ADR 0001 — Entorno local, alojamiento y proveedores

**Fecha** 7 de diciembre de 2026

**Estado** entorno local y destino de despliegue adoptados. Implementación en el VPS pendiente de la Fase 8.

## Decisión

El destino de AI Atlas es un VPS personal administrado con Dokploy y Docker Compose. Se prevé ejecutar Next.js, FastAPI y PostgreSQL con pgvector en el mismo VPS. Traefik publicará la web por HTTPS. La API y la base quedarán en redes privadas, PostgreSQL usará almacenamiento persistente y GitHub Actions controlará el despliegue después de un CI exitoso. Esta decisión sustituye la propuesta inicial de alojar los componentes en servicios gestionados separados. [Guía de despliegue](../DESPLIEGUE_Y_ENTREGA.md)

El entorno de Fase 0 conserva PostgreSQL 17 con pgvector 0.8.2, FastAPI sobre Python 3.12 y Next.js sobre Node 22. Las imágenes se fijan por digest y las dependencias por versión y lockfile. La autenticación de confianza de PostgreSQL es para desarrollo. Producción requiere credenciales por rol, copias de seguridad verificadas y migraciones controladas. La API arranca con `ops`, cuya liveness verifica HTTP y cuya readiness comprueba PostgreSQL y pgvector.

## Acceso, capacidad y presupuesto

| Componente | Estado |
|---|---|
| VPS y Dokploy | Destino confirmado por el propietario y acceso de lectura al panel comprobado. Quedan por verificar el acceso para operar el proyecto, DNS, TLS y capacidad disponible para los builds, BGE-M3 y PostgreSQL. |
| GitHub | Repositorio público y Actions verificados. [AI Atlas](https://github.com/iovargasjeff/ai-atlas) |
| Gemini API | El modelo, la clave y la cuota están pendientes de verificación. Confirmar el presupuesto de uso y revisar los términos del nivel seleccionado. [Precios](https://ai.google.dev/gemini-api/docs/pricing) · [Términos](https://aistudio.google.com/docs/terms) |
| Hugging Face Hub | BGE-M3 es accesible públicamente y su ficha declara MIT. Se observó la revisión `5617a9f61b028005a4858fdac845db406aefb181`. La fase de indexación fijará y probará la revisión que use. [Model card](https://huggingface.co/BAAI/bge-m3) |
| OpenRouter y Artificial Analysis | El catálogo público de OpenRouter respondió HTTP 200. Artificial Analysis queda como enriquecimiento opcional sujeto a plan y autorización. [OpenRouter](https://openrouter.ai/docs/api/api-reference/models/get-models) · [Artificial Analysis](https://artificialanalysis.ai/data-api/docs) |

El entorno local y CI de la Fase 0 funcionan sin servicios de pago. La Fase 4 verifica las credenciales y el presupuesto de Gemini cuando se incorpora el generador. La Fase 8 verifica el VPS, la capacidad y los costos operativos del despliegue y los respaldos. Se adopta MIT para el código original. Las fuentes y variantes del catálogo se revisarán según sus permisos y estados en el [plan de ETL](../FUENTES_Y_ETL.md).
