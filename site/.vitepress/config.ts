import { defineConfig } from "vitepress"

export default defineConfig({
  lang: "es-PY",
  title: "Sales Agent 🇵🇾",
  description: "Un agente que toma pedidos por chat para una distribuidora paraguaya ficticia.",
  head: [["link", { rel: "icon", href: "/favicon.svg", type: "image/svg+xml" }]],
  // The default colors of the comments are hard to read.
  markdown: { theme: { light: "github-light-high-contrast", dark: "github-dark-high-contrast" } },
  themeConfig: {
    // The pages that are not written yet have no link.
    sidebar: [
      {
        text: "Empezar",
        items: [
          { text: "Qué es", link: "/" },
          { text: "Recorrido guiado", link: "/recorrido" },
        ],
      },
      {
        text: "Por dentro",
        items: [
          { text: "Cómo funciona", link: "/como-funciona" },
          { text: "Seguridad", link: "/seguridad" },
          { text: "Resultados", link: "/resultados" },
        ],
      },
      {
        text: "En preparación",
        items: [
          { text: "Decisiones" },
        ],
      },
    ],
    outline: { label: "En esta página" },
    docFooter: { prev: "Anterior", next: "Siguiente" },
    darkModeSwitchLabel: "Tema",
    lightModeSwitchTitle: "Usar el tema claro",
    darkModeSwitchTitle: "Usar el tema oscuro",
    sidebarMenuLabel: "Menú",
    returnToTopLabel: "Volver arriba",
    skipToContentLabel: "Ir al contenido",
    notFound: {
      title: "Esta página no existe",
      quote: "Puede que haya cambiado de lugar.",
      linkLabel: "Ir al inicio",
      linkText: "Ir al inicio",
    },
    search: {
      provider: "local",
      options: {
        locales: {
          root: {
            translations: {
              button: { buttonText: "Buscar", buttonAriaLabel: "Buscar" },
              modal: {
                displayDetails: "Mostrar más detalle",
                resetButtonTitle: "Borrar la búsqueda",
                backButtonTitle: "Cerrar la búsqueda",
                noResultsText: "No hay resultados para",
                footer: {
                  selectText: "abrir",
                  selectKeyAriaLabel: "Enter",
                  navigateText: "moverse",
                  navigateUpKeyAriaLabel: "Flecha arriba",
                  navigateDownKeyAriaLabel: "Flecha abajo",
                  closeText: "cerrar",
                  closeKeyAriaLabel: "Escape",
                },
              },
            },
          },
        },
      },
    },
  },
})
