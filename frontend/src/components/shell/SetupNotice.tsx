"use client";

import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Info, X } from "lucide-react";
import { useI18n } from "@/i18n/client";
import type { SetupState } from "@/lib/api";

const DISMISS_KEY = "newstracker.setup-notice.dismissed";

/**
 * Toast shown when the install has no keys: the news is the synthetic demo dataset (or nothing is
 * being collected) and/or answers have no LLM. Dismissed for the browser session only, so it comes
 * back until the keys are set.
 */
export function SetupNotice({ setup }: { setup: SetupState | null }) {
  const { t } = useI18n();
  const [dismissed, setDismissed] = useState(true); // hidden until we know, avoids a flash after dismissal

  useEffect(() => {
    try {
      setDismissed(sessionStorage.getItem(DISMISS_KEY) === "1");
    } catch {
      setDismissed(false);
    }
  }, []);

  if (!setup) return null;
  const lines = [
    setup.demoData ? t.setup.demoNews : !setup.newsKey ? t.setup.noNews : null,
    !setup.llmKey ? t.setup.noLlm : null,
  ].filter((l): l is string => l !== null);
  if (lines.length === 0) return null;

  const dismiss = () => {
    setDismissed(true);
    try {
      sessionStorage.setItem(DISMISS_KEY, "1");
    } catch {
      /* storage blocked: dismissal lasts until reload */
    }
  };

  return (
    <AnimatePresence>
      {!dismissed && (
        <motion.aside
          role="status"
          aria-live="polite"
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: 16 }}
          transition={{ duration: 0.3 }}
          className="fixed inset-x-4 bottom-24 z-40 rounded-[var(--radius-md)] border border-line bg-linen p-4 shadow-[var(--shadow-soft)] md:inset-x-auto md:bottom-6 md:right-6 md:w-96"
        >
          <div className="flex items-start gap-3">
            <span className="mt-0.5 rounded-full bg-lychee p-1.5">
              <Info size={16} aria-hidden />
            </span>
            <div className="min-w-0 flex-1">
              <p className="font-display text-sm font-bold">{t.setup.title}</p>
              <ul className="mt-1 space-y-1.5 text-sm text-muted">
                {lines.map((l) => (
                  <li key={l}>{l}</li>
                ))}
              </ul>
            </div>
            <button
              type="button"
              onClick={dismiss}
              aria-label={t.setup.dismiss}
              className="-m-1 rounded-[var(--radius-sm)] p-1.5 hover:bg-stone"
            >
              <X size={16} />
            </button>
          </div>
        </motion.aside>
      )}
    </AnimatePresence>
  );
}
