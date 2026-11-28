"use client";

import clsx from "clsx";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion } from "motion/react";
import { PanelLeftClose, PanelLeftOpen } from "lucide-react";
import { useEffect, useState } from "react";
import { useI18n } from "@/i18n/client";
import { EASE_FELIX } from "@/components/motion";
import { NAV, isActive, type ShellCompany } from "./nav";
import { TickerBadge } from "./TickerBadge";

const STORAGE_KEY = "sidebar-collapsed";

export function Sidebar({ companies }: { companies: ShellCompany[] }) {
  const { t } = useI18n();
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);

  useEffect(() => {
    try {
      setCollapsed(localStorage.getItem(STORAGE_KEY) === "1");
    } catch {}
  }, []);

  function toggle() {
    setCollapsed((c) => {
      try {
        localStorage.setItem(STORAGE_KEY, c ? "0" : "1");
      } catch {}
      return !c;
    });
  }

  return (
    <motion.aside
      animate={{ width: collapsed ? 76 : 264 }}
      transition={{ duration: 0.4, ease: EASE_FELIX }}
      className="sticky top-0 hidden h-dvh shrink-0 flex-col overflow-hidden border-r border-line bg-white/70 px-3 py-4 backdrop-blur md:flex"
    >
      <div className={clsx("flex items-center pb-5", collapsed ? "justify-center" : "justify-between px-2")}>
        {!collapsed && (
          <Link href="/" className="flex items-center gap-2" aria-label="felix">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/felix-logo.svg" alt="felix" width={72} height={26} />
            <span className="rounded-full bg-lime px-2 py-0.5 text-[0.6rem] font-semibold uppercase tracking-wider text-slate">
              news
            </span>
          </Link>
        )}
        <button
          type="button"
          onClick={toggle}
          title={collapsed ? t.nav.expand : t.nav.collapse}
          aria-label={collapsed ? t.nav.expand : t.nav.collapse}
          className="rounded-[var(--radius-sm)] p-2 text-muted transition-colors hover:bg-stone hover:text-slate"
        >
          {collapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
        </button>
      </div>

      <SectionLabel collapsed={collapsed}>{t.nav.menu}</SectionLabel>
      <nav className="space-y-1">
        {NAV.map((item) => {
          const active = isActive(pathname, item.href);
          const Icon = item.icon;
          return (
            <Link
              key={item.key}
              href={item.href}
              title={collapsed ? t.nav[item.key] : undefined}
              className={clsx(
                "relative isolate flex items-center gap-3 rounded-[var(--radius-md)] px-3 py-2.5 text-sm font-medium transition-colors",
                collapsed && "justify-center px-0",
                active ? "text-slate" : "text-muted hover:bg-stone/70 hover:text-slate",
              )}
            >
              {active && (
                <motion.span layoutId="nav-active" className="absolute inset-0 -z-10 rounded-[var(--radius-md)] bg-stone" />
              )}
              <Icon size={18} strokeWidth={1.8} />
              {!collapsed && <span className="flex-1">{t.nav[item.key]}</span>}
              {!collapsed && active && <span className="h-1.5 w-1.5 rounded-full bg-evergreen" />}
            </Link>
          );
        })}
      </nav>

      <SectionLabel collapsed={collapsed} className="mt-6">
        {t.nav.companies}
      </SectionLabel>
      <div className="-mx-1 flex-1 space-y-0.5 overflow-y-auto px-1">
        {companies.map((c, i) => {
          const href = `/company/${encodeURIComponent(c.ticker)}`;
          const active = isActive(pathname, href);
          return (
            <Link
              key={c.slug}
              href={href}
              title={collapsed ? c.name : undefined}
              className={clsx(
                "flex items-center gap-3 rounded-[var(--radius-md)] p-1.5 transition-colors",
                collapsed && "justify-center",
                active ? "bg-stone" : "hover:bg-stone/70",
              )}
            >
              <TickerBadge ticker={c.ticker} index={i} />
              {!collapsed && (
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-sm font-medium text-slate">{c.name}</span>
                  <span className="block text-xs text-muted">
                    {c.ticker} · {c.articles} {t.common.articles}
                  </span>
                </span>
              )}
            </Link>
          );
        })}
      </div>
    </motion.aside>
  );
}

function SectionLabel({ children, collapsed, className }: { children: React.ReactNode; collapsed: boolean; className?: string }) {
  if (collapsed) return <div className={clsx("mx-auto mb-2 h-px w-6 bg-line", className)} />;
  return <div className={clsx("mb-2 px-3 text-[0.65rem] font-semibold uppercase tracking-[0.14em] text-slate-50", className)}>{children}</div>;
}
