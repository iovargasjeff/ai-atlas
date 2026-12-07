# Fases de desarrollo — AI Atlas

## Método de ejecución

Cada fase produce un incremento verificable. El agente/desarrollador debe leer `ARQUITECTURA.md` y documentos relacionados, implementar solo el alcance actual, correr pruebas, registrar decisiones y actualizar el checklist. No marcar tareas por supuestas implementaciones ni saltar pruebas. La duración depende del equipo; no se fija un plazo sin conocer disponibilidad.

## Fase 0 — Inicialización y decisiones

**Objetivo:** entorno reproducible y acuerdos técnicos.

- [x] Crear repositorio GitHub público, README, licencia del código (MIT propuesta), `.gitignore`, `.env.example` sin claves.
- [x] Crear monorepo `apps/web`, `apps/api`, `data/seeds`, `docs`, `infra`, `scripts`.
- [x] Inicializar Next.js/TypeScript y FastAPI; fijar versiones y lockfiles.
- [x] Docker Compose con PostgreSQL/pgvector, API y web; health checks.
- [x] Configurar Ruff, mypy, pytest, ESLint, TypeScript y CI básico.
- [x] Confirmar alojamiento, licencia del código y costo del entorno inicial. Registrar los accesos comprobados y las verificaciones que corresponden a fases posteriores en el ADR.

**Salida:** `docker compose up --build` levanta entorno local y `/health/live` responde 200; PR con CI verde. Dependencias: ninguna.

El entorno local y CI de la Fase 0 funcionan sin servicios de pago. El VPS personal con Dokploy es el destino confirmado. Las fases 1–3 usan PostgreSQL local, fuentes autorizadas y embeddings locales. La Fase 4 verifica Gemini y la Fase 8 verifica el entorno de producción. [ADR de entorno y proveedores](adr/0001-entorno-y-proveedores.md) · [Evidencia](evidence/fase-0.md)

## Fase 1 — Esquema y semillas históricas

**Objetivo:** catálogo relacional independiente del LLM.

- [x] Migraciones de organizaciones, familias, modelos, aliases, modalidades, hechos, eventos, precios, benchmarks y fuentes.
- [x] Incorporar manifiesto de 15 versiones históricas variadas (texto, imagen, video) con fuentes específicas y revisión de licencias.
- [x] Normalizar fechas, variantes y unidades; guardar datos ausentes como null.
- [x] Implementar repositorios y pruebas de identidad, integridad y procedencia.

**Salida:** migraciones reproducibles desde DB vacía, 15 fichas verificadas, segunda carga sin duplicados. Dependencia: fase 0.

[Evidencia de la Fase 1](evidence/fase-1.md)

## Fase 2 — ETL y conectores

**Objetivo:** obtener información automáticamente sin perder trazabilidad.

- [x] Implementar protocolo `SourceAdapter`, manifiesto, `manual_reviewed`, Hugging Face y OpenRouter.
- [x] Agregar GitHub REST/arXiv por IDs específicos; Artificial Analysis solo si autorización y plan lo permiten.
- [x] Parsers JSON/Markdown/HTML/PDF permitidos, hash, revisión, rate limits, timeouts, reintentos.
- [x] Staging y revisión de candidatos/conflictos; permitir `dry-run`.
- [x] Ampliar catálogo a 30 modelos/versiones revisados; conservar historial.
- [x] Pruebas con fixtures y fallos 429/403/timeouts, cambios de esquema y duplicados.

**Salida:** ejecución repetible y log por fuente; fallo de proveedor conserva snapshot válido. Dependencia: fase 1.

[Evidencia de la Fase 2](evidence/fase-2.md)

## Fase 3 — Knowledge base e índice vectorial

**Objetivo:** recuperar documentación multilingüe con referencias.

- [x] Tablas documentos/chunks y relaciones; índice de texto y búsqueda exacta con pgvector.
- [x] Procesar corpus autorizado por sección, con localizador, URL y metadatos.
- [x] Integrar encoder BGE-M3 con revisión fija; indexar por lotes y registrar versión.
- [x] Implementar búsqueda textual, semántica, filtros y fusión RRF.
- [x] Crear 15 preguntas iniciales para recuperar gold sources; medir recall@8.

**Salida:** consulta de prueba recupera fragmentos y URL de GPT-1, al menos una versión de imagen y una de video; no recupera documentos rechazados. Dependencia: fase 2.

[Evidencia de la Fase 3](evidence/fase-3.md)

## Fase 4 — Motor RAG y API funcional

**Objetivo:** aplicación RAG mínima demostrable.

- [x] Implementar router SQL/semántico/mixto, resolución de alias y consultas parametrizadas.
- [x] Implementar `LLMProvider` + adaptador Gemini, prompt de evidencia, respuestas JSON.
- [ ] Verificar clave, modelo y cuota de Gemini para el nivel elegido y acordar su presupuesto de uso antes de habilitar llamadas reales.
- [x] Validar citas, números y abstención; aplicar límites de uso y errores seguros.
- [x] Publicar endpoints de catálogo, timeline, comparación, chat y fuentes.
- [x] Probar el proveedor simulado y verificar la integración con PostgreSQL y fuentes reales.

**Salida:** flujo pregunta → recuperación → respuesta citada probado para las tres modalidades; preguntas sin evidencia se abstienen. Dependencia: fase 3. A partir de aquí existe el núcleo del trabajo académico.

La salida de esta fase se verificó en modo extractivo con fuentes reales. El usuario configuró Gemini y autorizó la prueba. Google reconoció el modelo y devolvió HTTP 503 al generar. La prueba de cuota sigue pendiente. [Evidencia de la Fase 4](evidence/fase-4.md)

## Fase 5 — Interfaz web

**Objetivo:** catálogo público usable, no un simple chat.

- [x] `/models`: búsqueda, filtros, paginación, fichas y variantes.
- [x] `/timeline`: eventos desde 2018 con filtros y fecha de corte.
- [x] `/compare`: 2–4 modelos, diferencias, unidades y fuentes.
- [x] `/chat`: preguntas sugeridas, referencias clicables, estados de carga/error/abstención.
- [x] Diseño responsive, navegación por teclado y estados de datos faltantes.

**Salida:** Playwright verifica navegación y flujo de chat con API de prueba; comparación no combina unidades incompatibles. Dependencia: fase 4; diseño puede empezar en paralelo a fase 2 si hay contratos definidos.

[Evidencia de la Fase 5](evidence/fase-5.md)

## Fase 6 — Cobertura, calidad de datos y automatización ETL

**Objetivo:** catálogo suficientemente representativo y mantenible.

- [x] Alcanzar meta de 100 modelos/versiones revisados (50/25/25 como objetivo flexible). Excluir aliases y filas pendientes del conteo.
- [x] Registrar fuentes y fechas, revisión de licencia por variante, duplicados y atributos nulos.
- [x] Configurar GitHub Actions para auditoría diaria y revisión semanal de la ingesta, con concurrencia controlada y acceso a la base de auditoría mediante un rol ETL.
- [x] Revisar retención y redistribución; deshabilitar fuentes no permitidas.

**Salida:** reporte de cobertura por año/modalidad/apertura, ejecuciones ETL repetibles, catálogo sin candidatos no aprobados. Dependencia: fases 2–4.

La programación de GitHub entra en vigor al incorporar el workflow a la rama principal. La ingesta persistente del VPS se configura en la Fase 8. [Evidencia de la Fase 6](evidence/fase-6.md)

## Fase 7 — Evaluación, seguridad y rendimiento

**Objetivo:** demostrar el valor real del RAG.

- [x] Construir 40 preguntas de evaluación, fuentes esperadas y hechos gold.
- [ ] Comparar LLM sin RAG vs RAG; recuperación vectorial vs híbrida.
- [ ] Medir recall, exactitud, precisión de citas, abstención, latencia y consumo.
- [x] Probar prompt injection, entradas inválidas, fuga de secretos, 429, límites globales y fallos de proveedor.
- [ ] Ajustar chunking/top-k y, solo si mejora, probar reranker.
- [x] Guardar resultados, denominadores y fallos en `docs/evidence/`.

**Salida:** cumplir metas o documentar brechas reproducibles y limitaciones; nunca inventar métricas. Dependencia: fases 4–6. [Resultados y brechas reproducibles](evidence/fase-7.md).

## Fase 8 — CI/CD y nube pública

**Objetivo:** desplegar con automatización verificable.

- [x] Verificar acceso al VPS y Dokploy, capacidad disponible y costo operativo de la configuración.
- [x] Configurar PostgreSQL con pgvector en Docker, volumen persistente, copias restaurables, roles y migraciones controladas.
- [x] Preparar el Compose de producción en Dokploy, configurar secretos y mantener FastAPI y PostgreSQL en redes privadas.
- [ ] Publicar Next.js por HTTPS con Traefik y configurar su proxy server-side hacia FastAPI.
- [ ] GitHub Actions: CI, despliegue en Dokploy condicionado a las pruebas, smoke tests y evidencia del commit publicado.
- [ ] Validar acceso público desde navegador sin sesión; registrar URL y versión.

**Salida:** una modificación inocua llega a nube por pipeline verde y es visible en app; probar rollback y guardar evidencia. Dependencia: fases 0–7; configurar infraestructura temprano sin exponer servicio sin límites. [Evidencia de la Fase 8](evidence/fase-8.md).

## Fase 9 — Publicación académica

**Objetivo:** cumplir cada requisito de entrega.

- [ ] README público con instalación, arquitectura, fuentes y limitaciones.
- [ ] Artículo técnico individual por integrante en Medium, Dev.to o Hashnode.
- [ ] Video público de construcción/demo, duración máxima 5:00.
- [ ] Enviar artículo y video al grupo Telegram y conservar confirmación.
- [ ] ZIP de enlaces con repo, aplicación pública, artículo y video; comprobar enlaces en sesión anónima antes de entregar.

**Salida:** enlaces reales y accesibles. Dependencia: fase 8.

## Prioridad si el plazo es corto

Completar primero fases 0–4, una UI pequeña de fase 5, despliegue de fase 8 y evaluación mínima de fase 7. Publicar el alcance real (por ejemplo 15–30 modelos) y registrar 100 como meta futura si no se logra. No sacrificar la recuperación con citas ni el despliegue automatizado por gráficos o cobertura superficial. La fase 9 sigue siendo obligatoria para la consigna.

## Definition of Done global

Código versionado, pruebas relevantes en verde, fuentes autorizadas y revisadas, secretos ausentes del repo, documentación actualizada, funcionalidades demostrables, limitaciones declaradas y evidencia de cada requisito académico. Un agente debe dejar un resumen de archivos modificados, comandos ejecutados, resultados y bloqueos por fase.
