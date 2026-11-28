"use client";

import Link from "next/link";
import { AnimatePresence, motion } from "motion/react";
import { X } from "lucide-react";
import { useEffect } from "react";
import { useI18n } from "@/i18n/client";
import { EASE_FELIX } from "@/components/motion";
import { NAV, type ShellCompany } from "./nav";
import { TickerBadge } from "./TickerBadge";

/** Mobile companies list: slides in from the left over a dimmed backdrop. */
export function CompanyDrawer({ open, onClose, companies }: { open: boolean; onClose: () => void; companies: ShellCompany[] }) {
  const { t } = useI18n();

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  return (
    <AnimatePresence>
      {open && (
        <div className="fixed inset-0 z-50 md:hidden" role="dialog" aria-modal aria-label={t.nav.companies}>
          <motion.button
            type="button"
            aria-label={t.nav.close}
            className="absolute inset-0 bg-slate/40 backdrop-blur-[2px]"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
          />
          <motion.aside
            className="absolute inset-y-0 left-0 flex w-[84%] max-w-80 flex-col bg-linen p-4 shadow-[var(--shadow-soft)]"
            initial={{ x: "-100%" }}
            animate={{ x: 0 }}
            exit={{ x: "-100%" }}
            transition={{ duration: 0.4, ease: EASE_FELIX }}
          >
            <div className="mb-4 flex items-center justify-between">
              <span className="font-display text-lg font-bold">{t.nav.companies}</span>
              <button type="button" onClick={onClose} aria-label={t.nav.close} className="rounded-[var(--radius-sm)] p-2 hover:bg-stone">
                <X size={18} />
              </button>
            </div>
            {NAV.filter((n) => n.mobileBar === false).map((n) => (
              <Link
                key={n.key}
                href={n.href}
                onClick={onClose}
                className="mb-4 flex min-h-12 items-center gap-3 rounded-[var(--radius-md)] bg-slate px-3 text-sm font-semibold text-lime"
              >
                <n.icon size={18} /> {t.nav[n.key]}
              </Link>
            ))}
            <div className="space-y-1 overflow-y-auto">
              {companies.map((c) => (
                <Link
                  key={c.slug}
                  href={`/company/${encodeURIComponent(c.ticker)}`}
                  onClick={onClose}
                  className="flex min-h-12 items-center gap-3 rounded-[var(--radius-md)] p-2 hover:bg-stone"
                >
                  <TickerBadge ticker={c.ticker} />
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-sm font-medium">{c.name}</span>
                    <span className="block text-xs text-muted">
                      {c.ticker} · {c.articles} {t.common.articles}
                    </span>
                  </span>
                </Link>
              ))}
            </div>
          </motion.aside>
        </div>
      )}
    </AnimatePresence>
  );
}
