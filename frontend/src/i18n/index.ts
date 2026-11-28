import { en, type Dictionary } from "./en";
import { es } from "./es";

export type Locale = "en" | "es";
export const LOCALES: Locale[] = ["en", "es"];
export const DEFAULT_LOCALE: Locale = "en";
export const LOCALE_COOKIE = "lang";

const DICTIONARIES: Record<Locale, Dictionary> = { en, es };

export function isLocale(value: string | undefined | null): value is Locale {
  return value === "en" || value === "es";
}

export function dictionary(locale: Locale): Dictionary {
  return DICTIONARIES[locale];
}

export type { Dictionary };
