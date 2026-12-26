import { defineConfig } from "vitepress"

// On GitHub Pages the site is inside a folder with the name of the repository.
const base = process.env.SITE_BASE ?? "/"

export default defineConfig({
  base,
  title: "Sales Agent 🇵🇾",
  head: [["link", { rel: "icon", href: `${base}favicon.svg`, type: "image/svg+xml" }]],
  // The default colors of the comments are hard to read.
  markdown: { theme: { light: "github-light-high-contrast", dark: "github-dark-high-contrast" } },
  // Every page exists in both languages with the same file name, so the menu can switch between them.
  locales: {
    root: {
      label: "Español",
      lang: "es-PY",
      description: "Un agente que toma pedidos por chat para una distribuidora paraguaya ficticia.",
      themeConfig: {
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
              { text: "Decisiones", link: "/decisiones" },
            ],
          },
        ],
        socialLinks: [{ icon: "github", link: "https://github.com/fabianskier/sales-agent", ariaLabel: "El código en GitHub" }],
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
        langMenuLabel: "Cambiar de idioma",
      },
    },
    en: {
      label: "English",
      lang: "en",
      description: "An agent that takes orders by chat for a fictional distributor in Paraguay.",
      themeConfig: {
        sidebar: [
          {
            text: "Start",
            items: [
              { text: "What it is", link: "/en/" },
              { text: "Guided tour", link: "/en/recorrido" },
            ],
          },
          {
            text: "Inside",
            items: [
              { text: "How it works", link: "/en/como-funciona" },
              { text: "Security", link: "/en/seguridad" },
              { text: "Results", link: "/en/resultados" },
              { text: "Decisions", link: "/en/decisiones" },
            ],
          },
        ],
        socialLinks: [{ icon: "github", link: "https://github.com/fabianskier/sales-agent", ariaLabel: "The code on GitHub" }],
      },
    },
  },
  themeConfig: {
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
