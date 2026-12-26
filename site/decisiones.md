# Decisiones

Qué elegimos, qué dejamos afuera y qué nos haría cambiar de idea. Ninguna es la única respuesta posible: son las que convienen a una
demo chica que se tiene que poder explicar entera.

## Del agente

### El modelo propone y el código decide

- **Alternativa:** darle a Claude una herramienta para confirmar pedidos y pedirle en las instrucciones que la use con cuidado.
- **Por qué no:** una instrucción se puede ignorar o esquivar. Una herramienta que no existe, no.
- **Lo que cuesta:** la persona tiene que apretar un botón. No puede cerrar un pedido solo escribiendo.

### El bucle escrito a mano

- **Alternativa:** un framework de agentes, que ya trae el bucle hecho.
- **Por qué no:** son pocas líneas, y entenderlas era parte del objetivo. Así se ve qué se envía, qué se ejecuta y dónde se corta.
- **Cuándo cambiaría:** si hicieran falta varios agentes coordinados o tareas que duren horas.

### Claude Haiku 5.5

| Modelo | Costo del mismo mensaje |
|---|---|
| Haiku 5.5 | USD 0,00008 |
| Sonnet 5.6 | USD 0,00244 |
| Opus 5.6 | USD 0,00386 |

- **Por qué Haiku:** en esa primera prueba costó unas 30 veces menos que Sonnet, y después pasó todos los casos de ajuste.
- **También probamos un modelo local**, `qwen3:14b`. Usó bien las herramientas, pero tardó entre 10 y 49 segundos por llamada.
- **Lo que no sabemos:** si Sonnet acertaría más en los [casos reservados](/resultados). No los corrimos con él.
- **Cuándo cambiaría:** si los errores costaran más que la diferencia de precio.

### Evals corregidos con código

- **Alternativa:** usar otro modelo como juez de las respuestas.
- **Por qué no:** revisar la nota con código es gratis y da siempre el mismo resultado.
- **Lo que cuesta:** no nota una frase confusa si los datos están bien. Esas las encontramos leyendo las charlas.

### Sin MCP

- **Qué es:** un estándar para que distintas aplicaciones compartan herramientas con un modelo.
- **Por qué no:** acá un solo programa usa las herramientas, así que sería una pieza más sin beneficio.
- **Cuándo cambiaría:** si otra aplicación necesitara las mismas herramientas.

## Del negocio

### Funciona sin inteligencia artificial

- **Alternativa:** que todo pase por el chat.
- **Por qué no:** si Anthropic se cae o se llega al límite de gasto, el comercio igual tiene que poder pedir.
- **Cómo se cuida:** el código del negocio no puede usar nada del agente. Una prueba falla si alguien lo mezcla.

### SQL directo, sin ORM

Un **ORM** es una biblioteca que escribe las consultas a la base por vos.

- **Por qué no:** hay pocas tablas, y lo más delicado es el bloqueo del stock cuando dos personas confirman a la vez. Con SQL queda
  a la vista.
- **Cuándo cambiaría:** con muchas más tablas, donde escribir cada consulta a mano sería repetitivo.

### El precio que se vio es el que se confirma

- **Alternativa:** cobrar el precio nuevo si cambió mientras la persona decidía.
- **Por qué no:** nadie debería confirmar un total y pagar otro. Si cambió, incluso si bajó, se muestra la nota al día y se vuelve a
  confirmar.

### Sesiones en la base, no JWT

Un **JWT** es una credencial que se valida sola, sin consultar la base.

- **Por qué no:** justamente por eso es difícil anularla antes de que venza. Con la sesión guardada, **Salir** la corta en el momento.
- **Lo que cuesta:** una consulta a la base en cada pedido. Con este tamaño, no se nota.

## De la demo

### El chat no está publicado en internet

- **Por qué no:** habría que pagar un servidor y los mensajes de desconocidos, y resolver los [riesgos que faltan](/seguridad#lo-que-falta).
- **Lo que cuesta:** no hay un enlace para probarla con un clic. Se compensa con un solo comando para levantarla, el
  video y esta documentación.

### Langfuse en una computadora propia

- **Alternativas:** Laminar y Phoenix, que hacen algo parecido.
- **Por qué Langfuse:** era la más usada de las tres, y se puede instalar sin costo.
- **Límite que nos pusimos:** es solo para mirar. Si se apaga, el agente y el límite de gasto siguen igual.

### Lo que dejamos afuera

Crédito, cancelaciones, devoluciones, descuentos negociados, WhatsApp y pantallas para administrar productos. Suman trabajo sin mostrar
algo nuevo del agente, y preferimos una sola función completa: vender.

## Lo que haríamos distinto

- **Guardar desde el principio cada corrida de evals.** Las primeras se copiaron de la terminal, y en la primera faltan charlas.
- **Hacer más estricto el Claude simulado desde el comienzo.** Un cambio rompió todas las charlas de varios mensajes y las pruebas
  pasaron igual, porque el simulado no controlaba lo mismo que la API real.
- **Hablar antes con comercios de verdad.** Que prefieran un chat a un catálogo sigue siendo una suposición.
