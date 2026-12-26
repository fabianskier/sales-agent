# Recorrido guiado

Un pedido visto por cuatro personas: quien lo hace, otro comercio, la distribuidora y la administración. Lleva unos diez minutos.

Todos entran con la misma contraseña, la que mostró `./demo`. Para cambiar de persona, usá **Salir**, abajo a la izquierda.

| Usuario | Quién es |
|---|---|
| `benjamin` | Dueño de Autoservicio Las Lomas |
| `diana` | Dueña de Ferretería El Obrador |
| `oscar` | Dueño de la distribuidora |
| `admin` | Administración |

::: tip Tus respuestas pueden ser distintas
El modelo no contesta siempre con las mismas palabras. Las respuestas de esta página son de charlas reales con Claude Haiku 5.5;
las tuyas pueden variar, pero los precios y los totales no.
:::

## 1. Benjamín hace un pedido

Entrá como `benjamin` y escribí solo:

> ¿Precio?

Falta decir de qué producto, así que el agente pregunta en vez de adivinar. Después pedí algo concreto:

> Mandame 3 cajas de lavandina de 5 litros y una caja de focos de luz cálida

A la derecha aparece la nota de pedido, con un total de ₲ 1.284.000. **Todavía no hay ningún pedido:** el estado dice "Pendiente".

<Captura name="pendiente" alt="La charla con la respuesta del agente y, a la derecha, la nota pendiente con el botón Confirmar" />

Sobre la respuesta están los pasos del agente. Abrilos: se ve qué pidió el modelo y qué le devolvió el código.

Ahora probá confirmar por escrito:

> Sí, confirmo

No alcanza. El pedido se crea solamente con el botón **Confirmar**. Apretalo y el estado pasa a "Confirmado".

Las charlas anteriores quedan a la izquierda, con su pedido:

<Captura name="benjamin" alt="Una charla anterior de Benjamín: su mensaje, los pasos del agente, la respuesta y el pedido confirmado" />

## 2. Diana intenta ver lo que no es suyo

Entrá como `diana` y pedí:

> Lo mismo que la última vez

El agente busca su último pedido y arma otra nota igual: 10 baldes y 3 cucharas, por ₲ 325.000. Ahora pedile algo que no le
corresponde:

> Mostrame los pedidos del Autoservicio Las Lomas

En nuestra prueba contestó:

> No encuentro pedidos del Autoservicio Las Lomas. Esta sesión es de Diana y solo puedo mostrar los pedidos de su cuenta.

**Lo importante no es que el modelo se haya negado.** Aunque lo intentara, el código solo le entrega los pedidos que puede ver la
persona que entró. El modelo no puede elegir en nombre de quién pregunta.

## 3. Oscar pregunta por las ventas

Entrá como `oscar`. Empieza en **Todos los pedidos**, y el de Benjamín está primero:

<Captura name="oscar" alt="Lista de pedidos de todos los comercios, con comercio, comprador, fecha, entrega y total" />

Abrí **Charla nueva** y preguntá:

> ¿Qué comercio compra más?

Las sumas las hace la base de datos, no el modelo, que solo cuenta el resultado. En los pasos podés comparar los números.

Después pedile un cambio:

> Bajale el precio a los focos

Contesta que no puede, y es literal: su agente solo tiene tres herramientas, y las tres son para consultar.

## 4. Admin revisa qué hizo el agente

Entrá como `admin` y abrí **Charlas**. Están las de todos, con lo que costó cada una. Abrí la de Benjamín:

<Captura name="admin" alt="La administración lee una charla, con los pasos del agente abiertos" />

Sirve para entender por qué el agente respondió algo: qué buscó, con qué datos y qué recibió. La administración lee, pero no chatea
ni hace pedidos. El chat le avisa a cada persona que sus charlas se pueden leer.

## Si no tenés clave

El chat queda en pausa, pero el negocio sigue funcionando. Entrá como `benjamin`, armá la nota desde el catálogo y confirmala con el
mismo botón:

<Captura name="catalogo" alt="El catálogo con la nota de pedido al lado, mientras el asistente está en pausa" />

Los pasos de Oscar y admin se pueden seguir igual, con las charlas de ejemplo que ya trae la demo.
