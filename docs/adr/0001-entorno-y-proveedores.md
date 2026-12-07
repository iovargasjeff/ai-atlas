# ADR 0001 — Entorno local, licencias y proveedores

**Fecha** 7 de diciembre de 2026

**Estado** entorno local adoptado y contratación de infraestructura pendiente.

La Fase 0 usa Docker Compose con PostgreSQL 17 y pgvector 0.8.2, FastAPI sobre Python 3.12 y Next.js sobre Node 22. Las imágenes se fijan por digest y las dependencias por versión y lockfile. PostgreSQL queda aislado en una red interna y se inicializa con la extensión `vector`. Su autenticación de confianza corresponde al entorno local. La aplicación de nube tendrá TLS y roles separados para API, ETL y migraciones.

La API arranca con el slice `ops`. `/health/live` comprueba que el proceso atiende HTTP y `/health/ready` comprueba que PostgreSQL está accesible y tiene pgvector. Las demás capacidades quedan en las fases que las especifican.

## Planes y accesos comprobados

| Componente | Oferta y acceso observado |
|---|---|
| GitHub | El repositorio de la cuenta activa se verificó como público y con Actions habilitado. [AI Atlas](https://github.com/iovargasjeff/ai-atlas) |
| Vercel | Hobby ofrece un nivel gratuito para uso personal no comercial y sujeto a cuotas. La CLI rechazó la sesión guardada y el conector pidió volver a autenticarse. [Plan Hobby](https://vercel.com/docs/plans/hobby) |
| Supabase | El plan Free es candidato para una demo pequeña. `supabase projects list` terminó correctamente con la sesión disponible. El acceso a un proyecto específico de AI Atlas, sus roles, cuotas y conexión queda pendiente. [Planes](https://supabase.com/pricing) · [pgvector](https://supabase.com/docs/guides/database/extensions/pgvector) |
| Hugging Face | Los metadatos públicos de BGE-M3 respondieron y declararon MIT. Se observó la revisión `5617a9f61b028005a4858fdac845db406aefb181`; la fase de indexación fijará y probará su revisión antes de generar vectores. Para cuentas personales, crear un Docker Space en CPU Basic requiere PRO aunque ese hardware no tenga cargo por hora. El precio publicado de PRO era USD 9 al mes. Falta confirmar una cuenta con el plan y el permiso correspondientes. [Model card](https://huggingface.co/BAAI/bge-m3) · [Spaces](https://huggingface.co/docs/hub/en/spaces-overview) · [Precios](https://huggingface.co/pricing) |
| Google Cloud Run | Alternativa prevista para la API. La CLI autenticada pudo listar un proyecto visible. Faltan un proyecto designado para AI Atlas y la verificación de facturación, región y costo de red y cómputo. [Precios](https://cloud.google.com/run/pricing) |
| Gemini API | La cuota gratuita depende del modelo y proyecto. En esa modalidad las condiciones de Google contemplan el uso de contenido enviado y respuestas para mejorar sus servicios, con las excepciones regionales que el proveedor especifica. Faltan una clave, la comprobación de cuota y la selección del modelo. [Precios](https://ai.google.dev/gemini-api/docs/pricing) · [Términos](https://aistudio.google.com/docs/terms) |
| OpenRouter y Artificial Analysis | El catálogo público de OpenRouter respondió HTTP 200. Ese acceso permite revisar su API y la política de uso según el manifiesto ETL. Artificial Analysis queda como enriquecimiento opcional sujeto al plan y autorización. [Catálogo de OpenRouter](https://openrouter.ai/docs/api/api-reference/models/get-models) · [API de Artificial Analysis](https://artificialanalysis.ai/data-api/docs) |

Antes de elegir el proveedor de API se debe verificar conectividad TLS hacia la base gestionada. La documentación de Spaces limita la red saliente a los puertos 80, 443 y 8080, por lo que la conexión PostgreSQL directa requiere comprobar una vía compatible o usar el hosting alternativo. [Red de Spaces](https://huggingface.co/docs/hub/en/spaces-overview#networking)

## Presupuesto y licencias

La ejecución local y el CI de esta fase prescinden de servicios pagados y no requieren claves de aplicación. Queda por confirmar un techo de gasto para la nube. La aprobación de ese presupuesto y la confirmación de accesos preceden a contratar un plan o activar facturación.

Se adopta MIT para el código original. La licencia MIT declarada por BGE-M3 se aplica según sus propios términos. Las fuentes del catálogo se revisarán por documento y variante, con los permisos y estados de [Fuentes y ETL](../FUENTES_Y_ETL.md). La verificación de acceso al catálogo de OpenRouter no activa la ingesta.
