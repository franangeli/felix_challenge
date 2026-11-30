"use client";

import { useCallback, useState } from "react";
import { MotionRoot } from "@/components/motion";
import { I18nProvider } from "@/i18n/client";
import type { Locale } from "@/i18n";
import { BottomNav } from "./BottomNav";
import type { SetupState } from "@/lib/api";
import { CompanyDrawer } from "./CompanyDrawer";
import { SetupNotice } from "./SetupNotice";
import { Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";
import type { ShellCompany } from "./nav";

/** Desktop: sidebar + top bar. Mobile: top bar + bottom nav + companies drawer. */
export function AppShell({
  locale,
  companies,
  setup,
  footer,
  children,
}: {
  locale: Locale;
  companies: ShellCompany[];
  setup: SetupState | null;
  footer: string;
  children: React.ReactNode;
}) {
  const [drawer, setDrawer] = useState(false);
  const close = useCallback(() => setDrawer(false), []);
  return (
    <I18nProvider locale={locale}>
      <MotionRoot>
        <div className="flex min-h-dvh">
          <Sidebar companies={companies} />
          <div className="flex min-w-0 flex-1 flex-col">
            <TopBar companies={companies} onOpenCompanies={() => setDrawer(true)} />
            <main className="mx-auto w-full max-w-6xl flex-1 px-4 pb-28 pt-6 md:px-8 md:pb-12 md:pt-8">{children}</main>
            <footer className="mx-auto w-full max-w-6xl px-4 pb-28 text-xs text-muted md:px-8 md:pb-8">{footer}</footer>
          </div>
        </div>
        <BottomNav />
        <CompanyDrawer open={drawer} onClose={close} companies={companies} />
        <SetupNotice setup={setup} />
      </MotionRoot>
    </I18nProvider>
  );
}
