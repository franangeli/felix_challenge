"use client";

import clsx from "clsx";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion } from "motion/react";
import { useI18n } from "@/i18n/client";
import { NAV, isActive } from "./nav";

/** Mobile navigation (< md): fixed bottom bar, lime pill slides to the active item. */
export function BottomNav() {
  const { t } = useI18n();
  const pathname = usePathname();
  return (
    <nav
      aria-label={t.nav.menu}
      className="fixed inset-x-3 bottom-3 z-40 rounded-[var(--radius-lg)] border border-line bg-white/90 p-1.5 shadow-[var(--shadow-soft)] backdrop-blur-md md:hidden"
      style={{ paddingBottom: "max(0.375rem, env(safe-area-inset-bottom))" }}
    >
      <ul className="flex">
        {NAV.filter((item) => item.mobileBar !== false).map((item) => {
          const active = isActive(pathname, item.href);
          const Icon = item.icon;
          return (
            <li key={item.key} className="flex-1">
              <Link
                href={item.href}
                className={clsx(
                  "relative isolate flex min-h-12 flex-col items-center justify-center gap-0.5 rounded-[var(--radius-md)] text-[0.68rem] font-medium",
                  active ? "text-slate" : "text-muted",
                )}
              >
                {active && <motion.span layoutId="bottom-active" className="absolute inset-0 -z-10 rounded-[var(--radius-md)] bg-lime" />}
                <Icon size={20} strokeWidth={1.8} />
                {t.nav[item.key]}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
