"use client";

import { createContext, useCallback, useContext, useEffect, useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { LOCALE_COOKIE, dictionary, type Dictionary, type Locale } from "./index";

interface I18nState {
  locale: Locale;
  t: Dictionary;
  setLocale: (locale: Locale) => void;
  pending: boolean;
}

const I18nContext = createContext<I18nState>({ locale: "en", t: dictionary("en"), setLocale: () => {}, pending: false });

/**
 * Locale is switched optimistically: client components re-render in the new language on the click,
 * then server components refresh in a background transition. The refresh can wait behind long work on
 * the page (e.g. a streaming digest), so the UI must not wait for it.
 */
export function I18nProvider({ locale: serverLocale, children }: { locale: Locale; children: React.ReactNode }) {
  const router = useRouter();
  const [locale, setLocaleState] = useState<Locale>(serverLocale);
  const [pending, startTransition] = useTransition();

  useEffect(() => setLocaleState(serverLocale), [serverLocale]);

  const setLocale = useCallback(
    (next: Locale) => {
      document.cookie = `${LOCALE_COOKIE}=${next}; path=/; max-age=31536000; samesite=lax`;
      document.documentElement.lang = next;
      setLocaleState(next);
      startTransition(() => router.refresh());
    },
    [router],
  );

  return (
    <I18nContext.Provider value={{ locale, t: dictionary(locale), setLocale, pending }}>{children}</I18nContext.Provider>
  );
}

export function useI18n() {
  return useContext(I18nContext);
}

export function useSetLocale() {
  return useContext(I18nContext).setLocale;
}
