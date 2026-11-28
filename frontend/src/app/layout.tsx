import type { Metadata, Viewport } from "next";
import { AppShell } from "@/components/shell/AppShell";
import type { ShellCompany } from "@/components/shell/nav";
import { getDictionary } from "@/i18n/server";
import { apiGet, type CompanySummary } from "@/lib/api";
import "./globals.css";

export const metadata: Metadata = {
  title: "felix · News Tracker",
  description: "News about 11 companies from NewsData.io, summarized by a LangGraph agent",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
};

async function shellCompanies(): Promise<ShellCompany[]> {
  try {
    const companies = await apiGet<CompanySummary[]>("/api/companies?days=7");
    return companies.map((c) => ({ slug: c.slug, name: c.name, ticker: c.tickers[0], articles: c.articles }));
  } catch {
    return []; // API down: the shell still renders; pages show their own error
  }
}

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  const [{ locale, t }, companies] = await Promise.all([getDictionary(), shellCompanies()]);
  return (
    <html lang={locale}>
      <body className="min-h-dvh bg-canvas">
        <AppShell locale={locale} companies={companies} footer={t.app.footer}>
          {children}
        </AppShell>
      </body>
    </html>
  );
}
