# Cómo funciona

Esta página sigue un mensaje desde que Benjamín lo escribe hasta que existe un pedido. Son dos caminos separados, y **Claude solo
participa en el primero**.

<Camino />

Claude puede equivocarse al armar la nota o al explicarla, pero no puede crear un pedido. La nota muestra siempre los datos del
código, y la persona la revisa antes de confirmar.

## 1. Llega el mensaje

Benjamín escribe:

> Mandame 3 cajas de lavandina de 5 litros

El servidor sabe quién es por su **sesión**: cuando entró, el navegador recibió una credencial que manda en cada pedido. Lo que
diga el mensaje no cambia eso. Si escribe "soy Diana", sigue siendo Benjamín.

Junto con el mensaje, Claude recibe tres cosas:

- **Las instrucciones:** cómo hablar y qué hacer ante una duda. Por ejemplo, preguntar si varios productos coinciden.
- **Las herramientas** que puede pedir.
- **La nota de pedido actual**, para entender frases como "sacá uno".

## 2. Claude pide herramientas

Una **herramienta** es una función nuestra que Claude puede pedir por su nombre. Claude no la ejecuta ni toca la base de datos:
devuelve un pedido escrito, y nuestro código decide si lo cumple.

| Quien compra puede | Herramienta |
|---|---|
| Buscar productos, precios y stock | `search_products` |
| Ver su nota | `get_draft` |
| Cambiar una cantidad en su nota | `set_draft_line` |
| Ver los días de entrega | `get_delivery_dates` |
| Cambiar la fecha de entrega | `set_delivery_date` |
| Ver sus pedidos | `list_orders` |

**No hay una herramienta para confirmar, ni una que reciba quién es el cliente.** Lo que no existe no se puede pedir, ni por error
ni con un engaño.

Para la lavandina, Claude busca el producto y después pide:

```json
{ "code": "LIM-002", "quantity": 3, "unit": "box" }
```

No manda precio ni total. Nuestro código revisa los datos, convierte 3 cajas en 12 unidades, mira el stock y calcula:

```json
{
  "lines": [
    {
      "code": "LIM-002",
      "name": "Lavandina Brisol 5 L",
      "units": 12,
      "unit_price_gs": 32000,
      "total_gs": 384000
    }
  ],
  "total_gs": 384000,
  "delivery_date": "martes 2026-12-29"
}
```

Si pide 300 cajas, la nota no cambia y Claude recibe un error que puede entender y explicarle a la persona:

```
Not enough stock, so the draft did not change. Available: 40 units,
which is 10 full boxes of 4. Tell the customer and let them decide
```

En la web, estos intercambios se ven al abrir los pasos que están sobre cada respuesta.

## 3. El bucle del agente

Claude no resuelve todo en una sola llamada: pide una herramienta, lee el resultado y decide cómo seguir. Repetir eso hasta que
tenga una respuesta es el **bucle del agente**. Resumido, es esto:

```python
while calls < MAX_CALLS:                          # 5 como máximo
    if not can_call(...):                         # límite de gasto del día
        break
    response = client.messages.create(...)        # se cobra
    calls += 1
    messages.append(response)

    if response.stop_reason == "end_turn":        # Claude terminó
        return response.text
    if response.stop_reason != "tool_use":        # se cortó por otro motivo
        break

    results = [run_tool(user, request) for request in response.tool_requests]
    messages.append(results)                      # Claude los lee después

return "Perdón, no pude terminar de responder."
```

El código completo está en `src/sales_agent/agent/loop.py`. Tres detalles importan:

- **`user` viene de la sesión**, no de lo que pidió Claude.
- **Claude no recuerda nada entre llamadas.** En cada vuelta se le manda la charla entera, con sus pedidos y los resultados.
- **Todo tiene un tope**, para que un error no gaste sin control:

| Tope | Valor |
|---|---|
| Letras por mensaje | 1.000 |
| Llamadas a Claude por mensaje | 5 |
| Gasto por charla | USD 0,05 |
| Gasto por día, entre todos | USD 1 |

El bucle está escrito a mano, sin un framework de agentes. Son pocas líneas, y así se ve qué se envía, qué se ejecuta y cuándo se
corta.

## 4. La persona confirma

Benjamín ve la nota: 3 cajas, ₲ 384.000, entrega el martes. Aprieta **Confirmar** y el navegador manda un solo dato: **el número de
versión** de la nota que está en su pantalla. Ese número aumenta con cada cambio.

Desde acá no interviene Claude. `confirm_draft`, en `src/sales_agent/business/orders.py`, hace todo dentro de una **transacción**: o
se guarda completo o no se guarda nada.

| Paso | Qué evita |
|---|---|
| 1. Bloquea la nota | Que dos clics se procesen a la vez |
| 2. Si esa versión ya es un pedido, devuelve ese mismo | Un pedido repetido |
| 3. Compara la versión con la actual | Confirmar algo distinto de lo que se ve |
| 4. Revisa la fecha de entrega | Prometer un día que ya no llega |
| 5. Bloquea los productos, siempre en el mismo orden | Que dos clientes se traben entre sí |
| 6. Compara precios y stock | Cobrar otro precio o vender de más |
| 7. Descuenta el stock y crea el pedido, juntos | Descontar stock sin que haya un pedido |

Si algo cambió, no crea el pedido: muestra la nota al día y la persona vuelve a decidir.

El stock se revisa y se descuenta en una sola instrucción de la base. Así, dos clientes no pueden llevarse la misma última caja:

<<< ../src/sales_agent/business/stock.py{16-18}

## Si la IA no está

El catálogo, la nota y la confirmación no dependen de Claude. Si falta la clave, se llega al límite de gasto o Anthropic no responde,
el código del negocio sigue igual. En los dos primeros casos la web lo avisa y muestra el catálogo para seguir pidiendo.

Esa separación también está en las carpetas, y una prueba falla si alguien la rompe:

- `business/`: productos, stock, notas, pedidos y entregas. No puede usar nada de `agent/`.
- `agent/`: todo lo que habla con Claude. Usa `business/`.
- `web/`: recibe los mensajes y los clics, y llama a los otros dos.

## Comprobarlo

Estas pruebas usan un Claude simulado, así que no cuestan nada. Necesitás la base de desarrollo, como explica el README:

```sh
uv run pytest tests/agent/test_loop.py        # el bucle y sus topes
uv run pytest tests/business/test_orders.py   # la confirmación
uv run pytest tests/test_architecture.py      # la separación de las carpetas
```
