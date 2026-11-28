// English UI strings. `es.ts` must have exactly the same keys (enforced by its type).
export const en = {
  app: {
    name: "News Tracker",
    tagline: "What the news says about 11 companies",
    footer: "Data: NewsData.io free plan (articles can be ~12 h delayed).",
  },
  nav: {
    overview: "Overview",
    board: "News board",
    ask: "Ask",
    reports: "Reports",
    status: "Status",
    companies: "Companies",
    menu: "Menu",
    collapse: "Collapse sidebar",
    expand: "Expand sidebar",
    openCompanies: "Open companies",
    close: "Close",
    askCta: "Ask the news",
  },
  lang: {
    label: "Language",
    en: "EN",
    es: "ES",
  },
  common: {
    loading: "Loading",
    articles: "articles",
    noData: "No data yet.",
  },
};

export type Dictionary = typeof en;
