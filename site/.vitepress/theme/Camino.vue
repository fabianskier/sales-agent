<script setup lang="ts">
import { useData } from "vitepress"

/** The two paths of a message: with Claude until there is a slip, and without it from the button to the order. */
const spanish = [
  {
    title: "Armar la nota: el modelo propone",
    steps: [
      { name: "Mensaje", text: "“Mandame 3 cajas de lavandina”" },
      { name: "Bucle del agente", text: "Consulta a Claude, que pide herramientas", withClaude: true },
      { name: "Código del negocio", text: "Revisa, calcula y guarda" },
      { name: "Nota pendiente", text: "Todavía no es un pedido" },
    ],
  },
  {
    title: "Confirmar: el código decide",
    steps: [
      { name: "Botón Confirmar", text: "Lo aprieta una persona" },
      { name: "Código del negocio", text: "Vuelve a revisar precio, stock y fecha" },
      { name: "Pedido", text: "Se crea una sola vez" },
    ],
  },
]

const translated: typeof spanish = [
  {
    title: "Fill the slip: the model proposes",
    steps: [
      { name: "Message", text: "“Send me 3 boxes of bleach”" },
      { name: "Agent loop", text: "Asks Claude, which requests tools", withClaude: true },
      { name: "Business code", text: "Checks, calculates and saves" },
      { name: "Pending slip", text: "Not an order yet" },
    ],
  },
  {
    title: "Confirm: the code decides",
    steps: [
      { name: "Confirm button", text: "A person presses it" },
      { name: "Business code", text: "Checks price, stock and date again" },
      { name: "Order", text: "Created only once" },
    ],
  },
]

const paths = useData().localeIndex.value === "en" ? translated : spanish
</script>

<template>
  <div class="camino">
    <section v-for="path in paths" :key="path.title">
      <p class="title">{{ path.title }}</p>
      <ol>
        <li v-for="step in path.steps" :key="step.name" :class="{ claude: step.withClaude }">
          <strong>{{ step.name }}</strong>
          <span>{{ step.text }}</span>
        </li>
      </ol>
    </section>
  </div>
</template>

<style scoped>
.camino {
  display: grid;
  gap: 24px;
  margin: 24px 0;
}

.title {
  margin: 0 0 8px;
  font-weight: 600;
  font-size: 14px;
}

ol {
  display: flex;
  gap: 28px;
  margin: 0;
  padding: 0;
  list-style: none;
}

li {
  position: relative;
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 4px;
  margin: 0;
  padding: 12px;
  border: 1px solid var(--vp-c-border);
  border-radius: 10px;
  font-size: 13px;
  line-height: 1.4;
}

/* The theme separates the items of every list. */
.camino li + li {
  margin-top: 0;
}

li span {
  color: var(--vp-c-text-2);
}

li.claude {
  border-color: var(--vp-c-brand-1);
}

li + li::before {
  position: absolute;
  top: 50%;
  left: -22px;
  content: "→" / "";
  color: var(--vp-c-text-2);
  font-size: 16px;
  transform: translateY(-50%);
}

@media (max-width: 767px) {
  ol {
    flex-direction: column;
  }

  li + li::before {
    top: -14px;
    left: 50%;
    content: "↓" / "";
    transform: translate(-50%, -50%);
  }
}
</style>
