"use client";

import { createContext, useCallback, useContext } from "react";
import { useRouter } from "next/navigation";
import { LOCALE_COOKIE, dictionary, type Dictionary, type Locale } from "./index";

const I18nContext = createContext<{ locale: Locale; t: Dictionary }>({ locale: "en", t: dictionary("en") });

export function I18nProvider({ locale, children }: { locale: Locale; children: React.ReactNode }) {
  return <I18nContext.Provider value={{ locale, t: dictionary(locale) }}>{children}</I18nContext.Provider>;
}

export function useI18n() {
  return useContext(I18nContext);
}

/** Switch locale: write the cookie (1 year) and re-render server components in the new language. */
export function useSetLocale() {
  const router = useRouter();
  return useCallback(
    (locale: Locale) => {
      document.cookie = `${LOCALE_COOKIE}=${locale}; path=/; max-age=31536000; samesite=lax`;
      router.refresh();
    },
    [router],
  );
}
