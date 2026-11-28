"use client";

import clsx from "clsx";
import { motion } from "motion/react";
import { LOCALES } from "@/i18n";
import { useI18n, useSetLocale } from "@/i18n/client";

/** EN / ES pill switch; the lime thumb slides to the active locale. */
export function LangToggle() {
  const { locale, t } = useI18n();
  const setLocale = useSetLocale();
  return (
    <div role="group" aria-label={t.lang.label} className="relative flex rounded-full bg-stone p-1 text-xs font-semibold">
      {LOCALES.map((l) => (
        <button
          key={l}
          type="button"
          onClick={() => l !== locale && setLocale(l)}
          aria-pressed={l === locale}
          className={clsx("relative z-10 min-w-10 rounded-full px-3 py-1.5 transition-colors", l === locale ? "text-slate" : "text-muted hover:text-slate")}
        >
          {l === locale && (
            <motion.span layoutId="lang-thumb" className="absolute inset-0 -z-10 rounded-full bg-lime shadow-[var(--shadow-card)]" />
          )}
          {t.lang[l]}
        </button>
      ))}
    </div>
  );
}
