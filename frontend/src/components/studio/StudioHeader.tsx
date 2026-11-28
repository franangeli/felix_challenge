"use client";

import clsx from "clsx";
import Link from "next/link";
import { motion } from "motion/react";
import { LogOut } from "lucide-react";
import { useI18n } from "@/i18n/client";
import { logoutAction } from "@/app/studio/actions";

type Tab = "runs" | "config" | "metrics";
const TABS: { key: Tab; href: string }[] = [
  { key: "runs", href: "/studio" },
  { key: "config", href: "/studio/config" },
  { key: "metrics", href: "/studio/metrics" },
];

export function StudioHeader({ active }: { active: Tab }) {
  const { t } = useI18n();
  return (
    <header className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl font-bold md:text-4xl">{t.studio.title}</h1>
          <p className="mt-1 text-sm text-muted">{t.studio.subtitle}</p>
        </div>
        <form action={logoutAction}>
          <button
            type="submit"
            className="inline-flex items-center gap-1.5 rounded-full border border-line px-3 py-1.5 text-xs font-medium text-muted hover:bg-stone hover:text-slate"
          >
            <LogOut size={14} /> {t.studio.logout}
          </button>
        </form>
      </div>
      <nav className="flex w-fit max-w-full gap-1 overflow-x-auto rounded-full bg-stone p-1 text-sm">
        {TABS.map((tab) => (
          <Link
            key={tab.key}
            href={tab.href}
            className={clsx(
              "relative isolate whitespace-nowrap rounded-full px-4 py-1.5 font-medium transition-colors",
              active === tab.key ? "text-slate" : "text-muted hover:text-slate",
            )}
          >
            {active === tab.key && (
              <motion.span layoutId="studio-tab" className="absolute inset-0 -z-10 rounded-full bg-white shadow-[var(--shadow-card)]" />
            )}
            {t.studio[tab.key]}
          </Link>
        ))}
      </nav>
    </header>
  );
}
