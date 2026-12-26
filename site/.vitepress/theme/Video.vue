<script setup lang="ts">
import { withBase } from "vitepress"
</script>

<template>
  <video
    class="captura"
    controls
    playsinline
    preload="none"
    width="1920"
    height="1080"
    :poster="withBase('/demo.jpg')"
    :src="withBase('/demo.mp4')"
    aria-label="Video de la demo, de dos minutos, narrado y con subtítulos"
  />
</template>

<style scoped>
video {
  width: 100%;
  height: auto;
}
</style>
