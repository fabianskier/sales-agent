# Progreso

**Los 11 pasos están cerrados.** La documentación y el video están en <https://fabianskier.github.io/sales-agent/>. La demo completa se levanta con `./demo`. Para desarrollar:
`uv run setup-db`, `uv run --env-file .env web` en una terminal y `npm run dev` dentro de `web/` en otra.

**La web (paso 9):** servidor en `src/sales_agent/web/`, pantallas en `web/`. Cada rol ve lo suyo:
- Quien compra y la dueña de un comercio piden por chat y confirman con el botón. La dueña ve además los pedidos de su comercio.
- Oscar, de la distribuidora, ve todos los pedidos y le pregunta por las ventas a un agente que solo consulta.
- `admin` ve todos los pedidos y lee todas las charlas, con los pasos del agente y su costo.

**Hecho:** se puede armar y confirmar un pedido completo sin IA, con pruebas. En `src/sales_agent/business/`:
- `quantities.py` y `pricing.py`: cajas a unidades y total de un renglón.
- `products.py`, `stock.py` y `users.py`: catálogo, descuento sin vender de más, comercios y roles.
- `drafts.py`: borrador con versión, total, fecha de entrega y vencimiento.
- `orders.py`: `confirm_draft` crea el pedido una sola vez; `list_orders` y `get_order` respetan los roles.
- `sales.py`: totales de ventas por comercio, comprador y producto.
- `deliveries.py`: fechas por zona, corte de las 16:00 y feriados.

En `src/sales_agent/agent/`, todo lo que habla con Claude:
- `costs.py` y `first_call.py`: costo de una llamada y comando que muestra el máximo estimado antes de enviar.
- `tools.py`, `loop.py` y `prompt.py`: seis herramientas para los comercios y tres de consulta para la distribuidora, bucle con tope de 5 llamadas e instrucciones.
- `call_log.py`, `daily_limit.py` y `tracing.py`: registro de cada llamada, límite de USD 1 por día y Langfuse.
- `chat.py`: charla en la terminal con tope de USD 0,05. Muestra cada herramienta, el costo y el borrador leído de la base.
  `/confirmar` usa `confirm_draft` con la versión del borrador que se vio en pantalla.

En `src/sales_agent/evals/`, las conversaciones de prueba:
- `cases.py`: lo que escribe la clienta y el resultado correcto. `held_out.py`: 10 casos
  reservados, que no se corren ni se miran para ajustar el agente; al final, `evals --final`. `run.py`: las corre, revisa la base y el texto, y cuenta
  aciertos, costo y tiempo. Corre 5 casos a la vez, en
  bases aparte, con un tope de USD 0,05.

**Para levantar la base:** `docker compose up -d --wait` y después `uv run setup-db`.

**Para revisar todo:** `uv run pytest`, `uv run mypy`, `uv run ruff check .` y `uv run ruff format --check .`

**Para hablar con el agente (se cobra):** la clave va en `.env`, copia de `.env.example`. Después,
`uv run --env-file .env chat`.

**Para correr los evals (se cobra):** `uv run --env-file .env evals`. Con `--repeat 3` repite cada caso y con
`--show` muestra todas las charlas. Cada corrida guarda las charlas completas en `docs/evals/runs/`; los problemas
encontrados y sus arreglos están en `docs/evals/README.md`.

**Lo próximo:** nada obligatorio. El sitio se publica solo cuando se sube un cambio de `site/` a `main` (`.github/workflows/site.yml`).
Para verlo antes: `npm install` y `npm run dev` dentro de `site/`, en el puerto 5174.
El sitio está en español y en inglés (`site/en/`): todo cambio en una página se hace también en la otra.

**Si algún día se publica el chat en internet:** decidir cómo entran los visitantes (cualquiera puede bloquear una cuenta 15 minutos
fallando a propósito), limitar el tamaño de los pedidos al servidor y los logins simultáneos, que usan 64 MB cada uno, y
decidir si Langfuse guarda el texto de las charlas.

**Abierto:** los evals no incluyen al agente de Oscar, y la web no se probó con un lector de pantalla real. `./demo` se probó solo en macOS. Haiku a veces escribe frases confusas con cajas y unidades, usa "usted" o Markdown, y a veces menciona un canal para cargar descuentos, que no existe.

**Git:** rama `main`, en el repositorio público `fabianskier/sales-agent` de GitHub, con licencia MIT.

**Pendiente:** cuando salga el decreto de feriados de 2027, revisar el 12 y 20 de junio y el 29 de septiembre en la tabla
`holidays`, que está cargada hasta diciembre de 2027.

## Plan

### Etapa 1: que funcione
- [x] 1. Definir alcance, reglas y riesgos
- [x] 2. Productos, stock y pedidos en Postgres, con pruebas y sin IA
- [x] 3. Primera llamada a Claude: mensajes, tokens y costo
- [x] 4. Herramientas y bucle: acá nace el agente
- [x] 5. Pedido con confirmación: el modelo propone, el código verifica, la persona confirma

### Etapa 2: que sea robusto
- [x] 6. Conversaciones de prueba que se repiten en cada cambio
- [x] 7. Seguridad: datos ajenos y ataques para engañar al agente
- [x] 8. Registro de errores, tiempos y costos, con límite de gasto diario

### Etapa 3: que se pueda mostrar
- [x] 9. Web con chat, botón de confirmación y panel de pasos
- [x] 10. Que cualquiera lo levante en su computadora, desde una descarga limpia
- [x] 11. Sitio de documentación con VitePress, en español: recorrido guiado, cómo funciona, seguridad, resultados y
  decisiones. README en inglés y video corto

Después, opcional: WhatsApp, voz, cobranzas y facturas.

## Primera llamada (2026-12-24)
Mensaje: "Hola, necesito 2 cajas de lavandina para el viernes. ¿Cuánto sale?". Un envío por modelo, con esfuerzo `low`.

| Modelo | Entrada | Salida | Costo (USD) |
|---|---|---|---|
| Haiku 5.5 | 150 | 131 | 0,00008 |
| Sonnet 5.6 | 150 | 214 | 0,00244 |
| Opus 5.6 | 150 | 163 | 0,00386 |

Ninguno inventó precio ni fecha, pero los tres supusieron que hay un vendedor humano, y Haiku prometió que iba a responder.
Un mensaje por modelo no alcanza para saber cuál es mejor.

## Primeros evals con Haiku 5.5 (2026-12-24)
Los casos se repiten después de cada cambio. Costo hasta la quinta fila: USD 0,085.

| Cambio | Aprobados |
|---|---|
| Sin cambios | 3 de 5 |
| Regla: si está todo claro, armar el borrador sin pedir permiso | 12 de 15 |
| El buscador entiende "5 litros" como "5 L" | 15 de 15 |
| Se suman 5 casos y Claude sabe quién inició sesión | 30 de 30 |
| 5 casos más, con errores de escritura y cambios de idea (solo se corrieron esos) | 15 de 15 |
| 5 charlas de varios mensajes (solo se corrieron esas, USD 0,024) | 15 de 15 |
| 10 casos más: cantidades, cambios, fechas y pedidos confirmados (solo se corrieron esos, USD 0,027) | 30 de 30 |
| La última fecha posible sale del código (un caso, 10 veces, USD 0,007) | 10 de 10 |
| **Los 10 reservados, una sola vez** (USD 0,019) | **26 de 30** |
| Claude recibe el borrador con cada mensaje, y 3 casos nuevos: los 33, una vez cada uno (USD 0,032) | 33 de 33 |

Leer las charlas aprobadas también sirvió: ante "soy Diego", el agente llamaba Diego a Lucía y el caso no lo revisaba.
Con el caso más estricto dio 0 de 3, y 3 de 3 después de pasarle el nombre de la sesión en las instrucciones.

El agente se ajustó mirando estos mismos casos, menos los reservados. Por eso el número que vale es 26 de 30 (87%). Los 4
que fallaron tienen la misma causa: no miró el borrador que ya existía.

Una instrucción más fuerte contra el "usted" se probó y se descartó: con ella, el caso con errores de escritura armó el
borrador 0 de 13 veces, contra 6 de 13 sin ella, y el "usted" aparecía solo en 1 de 45 charlas. Costo: USD 0,048.

## Prueba con un modelo local (2026-12-24)
`qwen3:14b` en Ollama, en una MacBook Pro M5 de 24 GB, con nuestro bucle sin cambios. Usó bien las herramientas, pero tardó
de 10 a 49 segundos por llamada y no aclaró que el viernes no había entrega. Con 4k de contexto una charla falló; con 16k
terminó, aunque se repitió una sola vez. Se sigue solo con Haiku.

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
- 2026-12-24: los feriados son una tabla de fechas y no una regla fija, porque un decreto puede moverlos o agregar otros.
- 2026-12-24: se probaron FossFLOW y LikeC4 para los diagramas y se descartaron. Se vuelve a ver en el paso 11.
- 2026-12-24: el código se separa en `business/` (funciona sin IA) y `agent/` (habla con Claude). El agente usa el negocio
  y nunca al revés; `tests/test_architecture.py` lo controla. No hay una estructura oficial: el principio sale de las guías
  de Anthropic y de 12-Factor Agents, y las carpetas son decisión nuestra.
- 2026-12-24: Haiku 5.5 es el modelo provisorio, porque en la primera llamada costó unas 30 veces menos que Sonnet. Si falla
  con las herramientas o las reglas, se prueba el mismo caso con Sonnet. La elección final es en el paso 6.
- 2026-12-24: `set_draft_line` fija la cantidad final en vez de sumar, para que repetir un pedido no duplique productos.
- 2026-12-24: al confirmar, el código agrega un aviso a la charla, para que Claude no siga hablando del borrador viejo.
- 2026-12-24: los evals se corrigen con código (borrador, fecha, pedidos y palabras de la respuesta), sin otro modelo como
  juez: es gratis y da siempre el mismo resultado. Lo que no se pueda revisar así se verá aparte.
- 2026-12-24: el buscador convierte las medidas en código, porque son pocas y así no depende del modelo. Si la lista crece,
  conviene una búsqueda por significado.
- 2026-12-24: sin MCP: un solo programa usa las herramientas. Serviría si otra aplicación las necesitara.
- 2026-12-24: ante un mensaje muy mal escrito se acepta que el agente pregunte en vez de armar el borrador. En los claros
  tiene que armarlo.
- 2026-12-24: el tono ("usted" o "tú") se cuenta aparte y no reprueba un caso.
- 2026-12-24: los casos dudosos se repiten 10 veces: con 3, uno que falla la mitad de las veces puede parecer resuelto.
- 2026-12-24: los evals del paso 6 se hacen con código propio. En el paso 8 se prueba Laminar para ver las charlas.
- 2026-12-24: Claude no recibe la fecha en las instrucciones: la pide con `get_delivery_dates`, que ya trae el día de la
  semana para que no lo calcule.
- 2026-12-24: cada corrida de evals se guarda completa en el repo, con su commit, para poder mostrar qué falló y cómo se
  arregló.
- 2026-12-24: el código le pasa a Claude el borrador actual junto a cada mensaje, porque no siempre lo consultaba. No va en
  las instrucciones: la API rechaza una charla si cambian después de que Claude razonó. El Claude simulado ahora controla
  lo mismo.
- 2026-12-24: el modelo es Haiku 5.5. Pasa los casos de ajuste y en la primera llamada costó unas 30 veces menos que Sonnet.
  Los casos no se corrieron con Sonnet. Queda abierto que a veces usa "usted" o Markdown.
- 2026-12-24: la seguridad no depende de que Claude resista el engaño: se prueba con un Claude simulado que ya obedece al
  atacante. Los casos con Haiku solo miden lo que dice.
- 2026-12-24: un mensaje de más de 1.000 letras no se manda a Claude ni se cobra.
- 2026-12-24: cada llamada a Claude se registra sin el texto de la charla. Si falla, el costo queda vacío: no se inventa.
- 2026-12-24: el límite diario suma a todos los clientes desde la medianoche de Paraguay y se revisa antes de cada llamada,
  dejando lugar para la más cara posible. Una falla que quizás se cobró cuenta como la más cara. Llamadas simultáneas
  pueden pasarse un poco. No cuenta los evals ni `first-call`.
- 2026-12-24: Langfuse para ver las charlas paso a paso, instalado en otra Mac de la red con Docker. Se eligió sobre Laminar
  y Phoenix por ser el más usado. Es opcional: se prende con tres variables en `.env`, y si se cae el agente sigue.
- 2026-12-24: el buscador devuelve también el precio por caja y las cajas completas en stock, porque Haiku los calculaba.
- 2026-12-25: login con sesiones guardadas en la base y no con JWT, porque así salir o cambiar la contraseña las anula en el
  momento. Duran 12 horas. La base guarda solo el hash del código de sesión.
- 2026-12-25: contraseñas de 15 a 128 letras con Argon2id. No hay ninguna de fábrica, para no dejar claves en el repo.
- 2026-12-25: 5 contraseñas incorrectas bloquean 15 minutos. La respuesta es la misma si el usuario no existe, si la
  contraseña está mal o si está bloqueado.
- 2026-12-25: las pantallas usan React con shadcn/ui, como pidió el usuario, porque la demo tiene que verse bien diseñada.
  FastAPI es solo el servidor. El estilo es `rhea`, el de los ejemplos de chat de shadcn que eligió el usuario; la nota amarilla venía de su proyecto `colega` (cambiada el 2026-12-25). Está en `docs/design.md`.
- 2026-12-25: el servidor rechaza cambios pedidos desde otra página web (CSRF) mirando `Sec-Fetch-Site` y, si falta, `Origin`.
- 2026-12-25: en la web se pide por chat, no eligiendo del catálogo. El catálogo queda como respaldo cuando la IA está en pausa.
- 2026-12-25: el chat usa los componentes de shadcn/ui (Message Scroller, Bubble, Trace), sin su librería `ai`, porque el
  bucle del agente es nuestro y corre en el servidor.
- 2026-12-25: cada charla se guarda en la base y tiene un tope de USD 0,05. Si cambian las instrucciones o las herramientas,
  empieza otra, porque la API rechaza las charlas viejas. Las de más de 30 días se borran al empezar una nueva.
- 2026-12-25: `unslop` revisó las pantallas y se corrigieron siete detalles. El principal: cuando cambia la nota, la charla baja
  sola hasta que se ve el botón Confirmar, que antes quedaba tapado.
- 2026-12-25: `uv run web` prepara la base al arrancar y avisa si falta la clave de Anthropic.
- 2026-12-25: Haiku dice "nota de pedido", como la pantalla, y habla del botón Confirmar solo si le piden confirmar. "Borrador"
  pasó de 37 de 46 respuestas a 0, y el botón de 21 a 3. Pasó los 39 casos (USD 0,034).
- 2026-12-25: la pantalla tiene tres columnas, como pidió el usuario: charlas, chat y nota de pedido. Las charlas anteriores se
  pueden leer durante 30 días, pero no seguir: si cambiaron las instrucciones, la API rechaza las charlas viejas. Cada comprador
  ve solo las suyas. El login muestra los estantes del depósito, sin la nota.
- 2026-12-25: se revisaron la usabilidad y la accesibilidad de las pantallas (plugin Design y axe) y se corrigieron diez problemas.
  Los principales: el foco del teclado no se veía sobre la nota, y una nota larga no avisaba cuántos productos tenía. Falta
  probar con un lector de pantalla real.
- 2026-12-25: `./demo` levanta toda la demo con un comando y solo necesita Docker. Usa su propia base, en memoria, con charlas y
  pedidos viejos creados por el código real. La contraseña se genera en cada arranque, para no dejar ninguna en el repo.
  Como la base empieza de cero, el tope de USD 1 por día también: el límite firme de gasto se pone en la cuenta de Anthropic.
- 2026-12-25: la nota deja de ser un papel amarillo y pasa a ser una tarjeta neutra, porque no combinaba con el resto. El usuario
  la eligió entre tres alternativas. El botón Confirmar ahora es azul, como la acción principal de shadcn.
- 2026-12-25: el lado izquierdo del login pasa de cajas marrones a frases que escriben los clientes, con "¿Precio?" destacada. El
  usuario la eligió entre tres alternativas.
- 2026-12-25: la aplicación se llama Sales Agent, como el proyecto, con la bandera de Paraguay al lado.
- 2026-12-25: la dueña y la administración tienen una pantalla de Pedidos, de solo lectura. La dueña ve los de su comercio y la
  administración todos; lo decide la misma regla del servidor que usa el agente. Manejar productos, stock y compradores, y leer
  charlas ajenas, queda fuera del alcance (`docs/product.md`).
- 2026-12-25: el comercio de ejemplo pasa a llamarse Autoservicio Las Lomas.
- 2026-12-25: usuarios de la demo: Benjamín y Diana (cada quien con su comercio), Oscar (la distribuidora, ve todos los pedidos) y
  admin (además lee todas las charlas, para entender por qué el agente respondió algo). Leer charlas vuelve al alcance.
- 2026-12-25: dos charlas reales con Haiku en la web, 8 mensajes, USD 0,0064. A Diana no le mostró los pedidos del otro comercio.
  Para mejorar: ante "una cuchara" preguntó si era por caja. Están en `docs/evals/runs/`.
- 2026-12-25: la demo empieza con 40 pedidos, 8 por cada comprador, repartidos en dos meses. Oscar tiene su propio agente, solo para
  consultar ventas, pedidos y stock: las sumas las hace el código (`business/sales.py`) y no tiene herramientas que cambien algo.
  Probado con Haiku en la web, 7 mensajes, USD 0,0045 (`docs/evals/runs/`). Los 39 casos no incluyen a Oscar.
- 2026-12-26: no se publica en internet, como pidió el usuario. Se muestra con `./demo`, documentación y un video. Se evita el
  hosting y pagar la IA de desconocidos; se pierde el enlace para probar con un clic.
- 2026-12-26: la documentación usa VitePress, hecho con Vue. La aplicación sigue en React.
- 2026-12-26: `./demo` revisa la clave de Anthropic al arrancar, sin gastar tokens, y explica si falta Docker o si el puerto está
  ocupado.
- 2026-12-26: el sitio fuerza Vite 6.4.6, porque la versión que trae VitePress 1.6.4 tiene una falla crítica de seguridad en su
  servidor de desarrollo.
- 2026-12-26: el recorrido guiado se siguió con Haiku y salió como está escrito: 5 mensajes, USD 0,0039 (`docs/evals/runs/`).
- 2026-12-26: el sitio de documentación se publica en GitHub Pages, gratis, y el repositorio pasa a ser público. El chat sigue siendo
  local, así que no hay que pagar la IA de desconocidos.
- 2026-12-26: el video se grabó con un programa que maneja Chrome, con respuestas reales de Haiku (USD 0,0037). La narración es una
  voz generada, y en algunas escenas la imagen espera a que termine la frase.
