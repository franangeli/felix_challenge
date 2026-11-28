"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ChevronRight, MessageCircleQuestion, Menu } from "lucide-react";
import { useI18n } from "@/i18n/client";
import { LangToggle } from "./LangToggle";
import { NAV, isActive, type ShellCompany } from "./nav";

export function TopBar({ companies, onOpenCompanies }: { companies: ShellCompany[]; onOpenCompanies: () => void }) {
  const { t } = useI18n();
  const pathname = usePathname();
  const crumb = breadcrumb(pathname, companies, t.nav);

  return (
    <header className="sticky top-0 z-30 border-b border-line bg-linen/80 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-3 px-4 md:px-8">
        <button
          type="button"
          onClick={onOpenCompanies}
          aria-label={t.nav.openCompanies}
          className="-ml-1 rounded-[var(--radius-sm)] p-2 text-slate hover:bg-stone md:hidden"
        >
          <Menu size={20} />
        </button>
        <Link href="/" className="md:hidden" aria-label="felix">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/felix-logo.svg" alt="felix" width={60} height={22} />
        </Link>

        <nav aria-label="breadcrumb" className="hidden min-w-0 items-center gap-1.5 text-sm md:flex">
          <span className="text-muted">{t.app.name}</span>
          <ChevronRight size={14} className="text-slate-50" />
          <span className="truncate font-medium text-slate">{crumb}</span>
        </nav>

        <div className="ml-auto flex items-center gap-2">
          <LangToggle />
          {!pathname.startsWith("/ask") && (
            <Link
              href="/ask"
              className="hidden items-center gap-2 rounded-full bg-lime px-4 py-2 text-sm font-semibold text-slate shadow-[var(--shadow-card)] transition-transform duration-200 ease-[var(--ease-felix)] hover:-translate-y-0.5 sm:inline-flex"
            >
              <MessageCircleQuestion size={16} />
              {t.nav.askCta}
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}

function breadcrumb(pathname: string, companies: ShellCompany[], nav: Record<string, string>): string {
  if (pathname.startsWith("/company/")) {
    const ticker = decodeURIComponent(pathname.split("/")[2] ?? "").toUpperCase();
    return companies.find((c) => c.ticker === ticker)?.name ?? ticker;
  }
  const item = NAV.find((n) => isActive(pathname, n.href));
  return item ? nav[item.key] : "";
}
