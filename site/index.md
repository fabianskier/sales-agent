# Qué es

Sales Agent toma pedidos por chat para una distribuidora paraguaya ficticia. Un comercio escribe como le escribiría a su
vendedor, un agente con inteligencia artificial arma la nota de pedido y una persona la confirma con un botón.

<Video />

El video dura dos minutos y tiene subtítulos. Las respuestas son de Claude Haiku 5.5, sin editar.

**La idea principal es que el modelo propone y el código decide.** Claude entiende el mensaje, pero los precios, los totales, el
stock, las fechas y los permisos salen siempre de código común, con pruebas. El modelo no puede confirmar un pedido.

Los productos, los comercios y las personas son inventados.

## Levantarlo en tu computadora

Necesitás [Docker](https://docs.docker.com/get-started/get-docker/) instalado y abierto. En macOS o Linux:

```sh
git clone https://github.com/fabianskier/sales-agent.git
cd sales-agent
./demo
```

Cuando termina, muestra una contraseña y abre <http://127.0.0.1:8080>. Cada vez que lo corrés empieza de cero, con 40 pedidos de
ejemplo. Para apagarlo:

```sh
./demo stop
```

### La clave de Anthropic

El chat necesita una [clave de Anthropic](https://platform.claude.com/), y cada mensaje se cobra en esa cuenta. En nuestras
pruebas, 20 mensajes costaron alrededor de USD 0,015. Copiá `.env.example` como `.env` y poné ahí la clave:

```sh
ANTHROPIC_API_KEY=tu-clave
```

Sin clave también podés recorrerlo: se pide desde un catálogo y se ven los pedidos y las charlas de ejemplo.

### Si algo no arranca

| Qué pasa | Qué hacer |
|---|---|
| El puerto 8080 está ocupado | `DEMO_PORT=8090 ./demo` |
| Anthropic rechaza la clave | Corregila en `.env` y volvé a correr `./demo` |
| Usás Windows | Corrélo dentro de [WSL](https://learn.microsoft.com/es-es/windows/wsl/install). Solo lo probamos en macOS |

Cuando esté andando, seguí con el [recorrido guiado](/recorrido).
