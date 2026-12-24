# Progreso

**Paso actual: 2. Productos, stock y pedidos** (terminado, falta que el usuario lo revise).

**Hecho:** herramientas de Python, `boxes_to_units`, `line_total`, Postgres en Docker, tabla `products`, comando
`setup-db` con datos inventados, `take_stock`, que descuenta sin vender de más, tablas `shops` y `users` con roles, y
el borrador con versión, total y vencimiento, `confirm_draft`, que crea el pedido una sola vez, la consulta de pedidos según el rol y las fechas de
entrega por zona. Todo con pruebas.

**Para levantar la base:** `docker compose up -d --wait` y después `uv run setup-db`.

**Lo próximo:** decidir si se tienen en cuenta los feriados. Después, paso 3: primera llamada a Claude, que necesita una
cuenta y una clave de Anthropic. El login va aparte, antes de la web. Las reglas están en `docs/product.md`.

## Plan

### Etapa 1: que funcione
- [x] 1. Definir alcance, reglas y riesgos
- [ ] 2. Productos, stock y pedidos en Postgres, con pruebas y sin IA
- [ ] 3. Primera llamada a Claude: mensajes, tokens y costo
- [ ] 4. Herramientas y bucle: acá nace el agente
- [ ] 5. Pedido con confirmación: el modelo propone, el código verifica, la persona confirma

### Etapa 2: que sea robusto
- [ ] 6. Conversaciones de prueba que se repiten en cada cambio
- [ ] 7. Seguridad: datos ajenos y ataques para engañar al agente
- [ ] 8. Registro de errores, tiempos y costos, con límite de gasto diario

### Etapa 3: que se pueda mostrar
- [ ] 9. Web con chat, botón de confirmación y panel de pasos
- [ ] 10. Publicación, copias de seguridad y forma de volver atrás
- [ ] 11. README, video corto y resultados medidos

Después de publicar, opcional: WhatsApp, voz, cobranzas y facturas.

## Decisiones
- 2026-12-22: una sola función, vender, completa y publicada.
- 2026-12-22: sin OpenSpec; alcanza con `docs/product.md` y reglas CUANDO / ENTONCES.
- 2026-12-22: skills `grill-me` y `grilling` copiados de github.com/mattpocock/skills (MIT), commit `6634aff`.
- 2026-12-22: alcance, reglas, roles y riesgos confirmados en `docs/product.md`. Crédito queda afuera.
- 2026-12-22: servidor y agente en Python; pantallas en TypeScript con React desde el paso 9. El usuario ya usó
  TypeScript y Elixir, hace tiempo que no usa Python: explicar las herramientas y comparar con TypeScript.
- 2026-12-22: WhatsApp es opcional. Antes hay que revisar políticas, límites del número de prueba y costos.
- 2026-12-22: la demo se enciende a pedido, con tope de USD 1 por día; cada instalación usa su propia clave.
- 2026-12-22: los catálogos reales son solo referencia y no se suben. Productos, marcas y precios son inventados.
- 2026-12-22: el golden set lo inventamos nosotros; no representa a clientes reales.
- 2026-12-22: Python 3.15 con uv (paquetes), pytest (pruebas), ruff (estilo) y mypy estricto (tipos).
- 2026-12-23: SQL directo con `psycopg`, sin ORM: son pocas tablas y el bloqueo de stock queda a la vista.
- 2026-12-23: Postgres 18 en el puerto 5433, porque el 5432 ya lo usa otro Postgres de esta computadora.
- 2026-12-23: Claude escribe el código y el usuario verifica cada paso, sin ejercicios.
- 2026-12-23: el stock se verifica y se descuenta en una sola sentencia SQL.
- 2026-12-23: el borrador guarda el precio que vio el cliente, y su versión nunca se reinicia: un botón viejo no puede
  coincidir con un borrador nuevo.
- 2026-12-23: confirmar dos veces la misma versión devuelve el mismo pedido. La base también lo impide con una regla única.
- 2026-12-23: al confirmar, los productos se bloquean en orden de código y se espera como máximo 3 segundos.
- 2026-12-23: un pedido ajeno y uno inexistente responden igual, para no revelar qué pedidos hay.
- 2026-12-24: el borrador siempre tiene fecha de entrega. Si se pasa el corte antes de confirmar, se muestra la nueva
  fecha y se confirma otra vez. Se puede pedir con hasta 30 días de anticipación.
