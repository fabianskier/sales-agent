<script setup lang="ts">
import { useData, withBase } from "vitepress"

const english = useData().localeIndex.value === "en"
const file = english ? "/demo-en" : "/demo"
</script>

<template>
  <video
    class="captura"
    controls
    playsinline
    preload="none"
    width="1920"
    height="1080"
    :poster="withBase(`${file}.jpg`)"
    :src="withBase(`${file}.mp4`)"
    :aria-label="
      english
        ? 'Two-minute video of the demo, with narration and captions'
        : 'Video de la demo, de dos minutos, narrado y con subtítulos'
    "
  />
</template>

<style scoped>
video {
  width: 100%;
  height: auto;
}
</style>
