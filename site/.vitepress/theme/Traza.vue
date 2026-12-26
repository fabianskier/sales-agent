<script setup lang="ts">
import { useData } from "vitepress"

/** One real message, with the times and costs that Langfuse recorded on 2026-12-26 (trace 90d4ffa2). In milliseconds. */
const total = 3894
const english = useData().localeIndex.value === "en"
const language = english ? "en" : "es-PY"
const steps = [
  { name: "Claude", text: english ? "asks to search for both products" : "pide buscar los dos productos", start: 1, length: 1020, cost: 0.00033 },
  { name: "search_products", text: "lavandina 5 litros", start: 1021, length: 3 },
  { name: "search_products", text: "foco luz cálida", start: 1024, length: 0 },
  { name: "Claude", text: english ? "asks to put them in the slip" : "pide cargarlos en la nota", start: 1025, length: 1477, cost: 0.00041 },
  { name: "set_draft_line", text: english ? "3 boxes of bleach" : "3 cajas de lavandina", start: 2502, length: 10 },
  { name: "set_draft_line", text: english ? "1 box of bulbs" : "1 caja de focos", start: 2512, length: 6 },
  { name: "Claude", text: english ? "writes the answer" : "escribe la respuesta", start: 2519, length: 1374, cost: 0.00045 },
]
const percent = (value: number) => `${(value / total) * 100}%`
const time = (value: number) =>
  value < 1 ? (english ? "under 1 ms" : "menos de 1 ms") : `${value.toLocaleString(language)} ms`
const usd = (value: number) => `USD ${value.toLocaleString(language, { minimumFractionDigits: 5 })}`
</script>

<template>
  <ol class="traza">
    <li v-for="(step, index) in steps" :key="index" :class="{ claude: step.cost }">
      <p>
        <strong>{{ step.name }}</strong>
        <span>{{ step.text }}</span>
        <span class="numbers">{{ time(step.length) }}<template v-if="step.cost">, {{ usd(step.cost) }}</template></span>
      </p>
      <div class="track" aria-hidden="true">
        <div :style="{ marginLeft: percent(step.start), width: percent(step.length) }" />
      </div>
    </li>
  </ol>
</template>

<style scoped>
.traza {
  margin: 24px 0;
  padding: 16px;
  border: 1px solid var(--vp-c-border);
  border-radius: 10px;
  list-style: none;
}

.traza li + li {
  margin-top: 12px;
}

p {
  display: flex;
  flex-wrap: wrap;
  gap: 0 8px;
  margin: 0 0 4px;
  font-size: 13px;
  line-height: 1.5;
}

p span {
  color: var(--vp-c-text-2);
}

.numbers {
  margin-left: auto;
  font-variant-numeric: tabular-nums;
}

.track {
  overflow: hidden;
  border-radius: 3px;
  background: var(--vp-c-bg-soft);
}

.track div {
  min-width: 3px;
  height: 8px;
  border-radius: 3px;
  background: var(--vp-c-text-2);
}

.claude .track div {
  background: var(--vp-c-brand-1);
}
</style>
