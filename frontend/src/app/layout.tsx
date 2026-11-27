import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Company News Tracker",
  description: "News about 11 companies from NewsData.io, summarized by a LangGraph agent",
};

const NAV = [
  { href: "/", label: "Companies" },
  { href: "/ask", label: "Ask" },
  { href: "/status", label: "Pipeline" },
];

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen">
        <header className="border-b border-line bg-surface">
          <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
            <Link href="/" className="flex items-center gap-2 font-bold tracking-tight">
              <span className="inline-block h-3 w-3 rounded-sm bg-accent" />
              Company News Tracker
            </Link>
            <nav className="flex gap-1 text-sm">
              {NAV.map((n) => (
                <Link key={n.href} href={n.href} className="rounded-md px-3 py-1.5 text-muted hover:bg-accent-soft hover:text-accent">
                  {n.label}
                </Link>
              ))}
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-6xl px-4 py-8">{children}</main>
        <footer className="mx-auto max-w-6xl px-4 pb-8 text-xs text-muted">
          Data: NewsData.io free plan (articles can be ~12 h delayed). Demo articles are synthetic and labelled.
        </footer>
      </body>
    </html>
  );
}
