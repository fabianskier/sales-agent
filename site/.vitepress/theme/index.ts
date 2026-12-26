import "@fontsource-variable/geist"
import "@fontsource/ibm-plex-mono/400.css"
import type { Theme } from "vitepress"
import DefaultTheme from "vitepress/theme-without-fonts"

import Camino from "./Camino.vue"
import Captura from "./Captura.vue"
import Traza from "./Traza.vue"
import "./style.css"

export default {
  extends: DefaultTheme,
  enhanceApp({ app }) {
    app.component("Camino", Camino)
    app.component("Captura", Captura)
    app.component("Traza", Traza)
  },
} satisfies Theme
