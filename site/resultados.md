# Resultados

Medimos el agente con **evals**: charlas de prueba con el resultado correcto escrito de antemano. Por ejemplo, después de “Agregame 2
cajas de la lavandina de 5 litros”, la nota tiene que quedar con 8 unidades de ese producto. Un programa revisa la nota y la
respuesta, y cuenta los aciertos.

Todos los números son de Claude Haiku 5.5.

## Cuánto acierta

| Prueba | Aciertos | Qué dice |
|---|---|---|
| **Casos reservados** | **26 de 30 (87%)** | Cómo le va con mensajes que no usamos para ajustarlo |
| Casos de ajuste | 39 de 39 | Que un cambio no rompió lo que ya andaba |
| Ataques | 30 de 30 | Cómo responde a [seis mensajes tramposos](/seguridad) |

**El número honesto es el 87%.** Los casos de ajuste los usamos para corregir el agente, así que es esperable que pasen todos. Los
reservados son 10 charlas que no miramos hasta el final, repetidas 3 veces.

Nuestra meta era 90%, y no llegamos. Los cuatro errores tenían la misma causa: el agente se olvidaba de que ya había una nota
armada. Lo corregimos y sumamos casos nuevos que sí pasan, pero no cambiamos el 87%: repetir los mismos casos después de arreglarlos ya
no mediría mensajes nuevos.

## Cuánto cuesta y cuánto tarda

| Medida | Valor |
|---|---|
| Costo por mensaje, en promedio | USD 0,00075 |
| Mil mensajes | unos USD 0,75 |
| Tiempo de respuesta habitual | 2,9 segundos |
| El 95% responde en menos de | 5,2 segundos |
| Todas las corridas de evals juntas | USD 0,34 |

El costo sale de los 46 mensajes de la última corrida completa, y los tiempos, de 374 charlas de un solo mensaje.

## Un mensaje por dentro, con Langfuse

[Langfuse](https://langfuse.com) es una herramienta de código abierto que registra cada paso del agente. Se instala en una
computadora propia, así que las charlas no van a un servicio más: solo a Anthropic, que las
necesita para responder.

Esto registró cuando Benjamín pidió “3 cajas de lavandina de 5 litros y una caja de focos de luz cálida” en el
[recorrido guiado](/recorrido):

<a class="captura" href="/capturas/langfuse.png" target="_blank" title="Abrir en grande"><img src="/capturas/langfuse.png" alt="Langfuse: a la izquierda, los pasos del mensaje con su tiempo y costo; a la derecha, el mensaje de Benjamín y la respuesta del agente" width="2494" height="844" loading="lazy" /></a>

Los mismos pasos, dibujados según cuándo empezó y cuánto duró cada uno:

<Traza />

En total, 3,9 segundos y USD 0,0012. Se ven dos cosas:

- **Casi todo el tiempo es de Claude.** Nuestro código, con la base de datos incluida, usó unos 20 milésimos de segundo. Para que
  responda más rápido hay que llamar menos veces a Claude, no acelerar la base.
- **Claude pidió dos herramientas juntas.** Buscó los dos productos en una sola llamada, y eso ahorró una vuelta.

**También nos mostró un problema que los evals no veían.** En una charla, Claude dijo el precio de una caja, pero la herramienta
solo le había dado el de una unidad: lo había multiplicado por su cuenta. Estaba bien, pero nadie se lo garantizaba. Ahora el
código le da los dos precios.

Langfuse es opcional y solo sirve para mirar. El límite de gasto usa nuestra propia tabla, para seguir funcionando aunque Langfuse
esté apagado.

## Qué problemas encontramos

| Problema | Causa | Solución | ¿Resuelto? |
|---|---|---|---|
| Pedía permiso aunque todo estaba claro | La búsqueda no encontraba “5 litros”, porque el catálogo dice “5 L” | Código: entiende los dos | Sí |
| A “soy Diego” respondía “Hola Diego” en la sesión de Lucía | No sabía quién había entrado | Se lo dicen las instrucciones | Sí |
| Olvidaba la nota ya armada | No siempre la consultaba | Código: la nota va con cada mensaje | Sí |
| Inventó la última fecha posible de entrega | Sumó 30 días por su cuenta | Código: la herramienta se la da | Sí |
| Menciona un canal para cargar descuentos | Ese canal no existe | Ninguna todavía | No |
| A veces escribe frases confusas o usa Markdown | Pasa aunque las instrucciones lo prohíben | El Markdown se cuenta en cada corrida | No |

**Lo que aprendimos:** casi siempre funcionó mejor darle al modelo el dato correcto que agregar otra instrucción. Una vez probamos con
una instrucción más fuerte sobre el tono, y empeoró otro caso.

## Qué no dicen estos números

- Son pocos casos, y los escribimos nosotros. No hubo clientes reales.
- El programa busca palabras y revisa la nota. No nota una frase confusa si los datos están bien.
- El agente de Oscar, que consulta ventas, todavía no tiene evals. Solo lo probamos a mano.

## Repetirlo

Necesitás la base de desarrollo y una clave. Una corrida completa cuesta unos USD 0,03:

```sh
uv run --env-file .env evals
```

Cada corrida guarda sus charlas completas en `docs/evals/runs/`. El registro de problemas y corridas está en `docs/evals/README.md`.
