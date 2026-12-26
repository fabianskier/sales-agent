<script setup lang="ts">
import { withBase } from "vitepress"

/**
 * A screenshot in the theme that the reader is using. The files are public/capturas/<name>-light.png and -dark.png.
 * With "single" there is one for both themes: public/capturas/<name>.png.
 */
const { name, single, width = 1240, height = 700 } = defineProps<{
  name: string
  alt: string
  single?: boolean
  width?: number
  height?: number
}>()

const versions = single
  ? [{ theme: "", file: `/capturas/${name}.png` }]
  : ["light", "dark"].map((theme) => ({ theme, file: `/capturas/${name}-${theme}.png` }))
</script>

<template>
  <a
    v-for="{ theme, file } in versions"
    :key="file"
    :class="['captura', theme]"
    :href="withBase(file)"
    target="_blank"
    title="Abrir en grande"
  >
    <img :src="withBase(file)" :alt="alt" :width="width" :height="height" loading="lazy" />
  </a>
</template>
