<script setup lang="ts">
import { withBase } from "vitepress"

/** A screenshot in the theme that the reader is using. The files are public/capturas/<name>-light.png and -dark.png. */
defineProps<{ name: string; alt: string }>()

const themes = ["light", "dark"]
</script>

<template>
  <a
    v-for="theme in themes"
    :key="theme"
    :class="['captura', theme]"
    :href="withBase(`/capturas/${name}-${theme}.png`)"
    target="_blank"
    title="Abrir en grande"
  >
    <img :src="withBase(`/capturas/${name}-${theme}.png`)" :alt="alt" width="1240" height="700" loading="lazy" />
  </a>
</template>
