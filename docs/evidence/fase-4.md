# Evidencia de la Fase 4

Pasaron 16 pruebas con una instancia temporal de PostgreSQL y las 30 fichas revisadas. Las consultas verificaron el anuncio de GPT-1 del 11 de junio de 2018, la licencia Apache-2.0 de FLUX.1 [schnell] y el lanzamiento de Sora Turbo del 9 de diciembre de 2024. Cada respuesta se construyó con evidencia y URL del catálogo. Se verificó la abstención para un modelo ficticio y para un precio sin observación.

El adaptador REST se probó con transporte simulado, incluida la selección inválida de IDs. El motor renderiza texto y números desde los hechos elegidos, y las URLs las asigna el servidor. Se verificaron la autenticación del servicio, la cuota persistente, los filtros, la paginación y los campos desconocidos. La prueba no hizo llamadas a Gemini, según lo indicado por el usuario.

Las comparaciones separan observaciones según unidad, moneda, proveedor, versión y condiciones. El catálogo inicial carece de precios y benchmarks verificados para comparar. La API devuelve resultados vacíos para esas métricas.
