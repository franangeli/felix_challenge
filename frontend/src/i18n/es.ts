import type { Dictionary } from "./en";

// Spanish UI strings. Typed as the English dictionary: a missing or extra key fails `tsc`.
export const es: Dictionary = {
  app: {
    name: "News Tracker",
    tagline: "Qué dicen las noticias sobre 11 empresas",
    footer: "Datos: plan gratuito de NewsData.io (las noticias pueden llegar con ~12 h de demora).",
  },
  nav: {
    overview: "Resumen",
    board: "Tablero",
    ask: "Preguntar",
    reports: "Reportes",
    status: "Estado",
    companies: "Empresas",
    menu: "Menú",
    collapse: "Contraer menú",
    expand: "Expandir menú",
    openCompanies: "Ver empresas",
    close: "Cerrar",
    askCta: "Pregúntale a las noticias",
  },
  lang: {
    label: "Idioma",
    en: "EN",
    es: "ES",
  },
  common: {
    loading: "Cargando",
    articles: "noticias",
    noData: "Todavía no hay datos.",
  },
};
