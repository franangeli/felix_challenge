import { Activity, BarChart3, Columns3, LayoutGrid, MessageCircleQuestion, Workflow, type LucideIcon } from "lucide-react";
import type { Dictionary } from "@/i18n";

export type NavKey = keyof Pick<Dictionary["nav"], "overview" | "board" | "ask" | "reports" | "status" | "studio">;

export interface NavItem {
  key: NavKey;
  href: string;
  icon: LucideIcon;
  mobileBar?: boolean; // false = only in the mobile drawer (the bottom bar fits five)
}

export const NAV: NavItem[] = [
  { key: "overview", href: "/", icon: LayoutGrid },
  { key: "board", href: "/board", icon: Columns3 },
  { key: "ask", href: "/ask", icon: MessageCircleQuestion },
  { key: "reports", href: "/reports", icon: BarChart3 },
  { key: "status", href: "/status", icon: Activity },
  { key: "studio", href: "/studio", icon: Workflow, mobileBar: false },
];

export function isActive(pathname: string, href: string): boolean {
  return href === "/" ? pathname === "/" : pathname === href || pathname.startsWith(`${href}/`);
}

export interface ShellCompany {
  slug: string;
  name: string;
  ticker: string;
  articles: number;
}

// Badge tints cycle through Felix's data colors, one per company, stable by list position.
const BADGE_TINTS = [
  "bg-lime text-slate",
  "bg-brand text-slate",
  "bg-papaya text-white",
  "bg-blueberry text-white",
  "bg-cactus text-slate",
  "bg-mango text-slate",
  "bg-evergreen text-white",
  "bg-sky text-slate",
  "bg-lychee text-slate",
  "bg-concrete text-slate",
  "bg-slate text-lime",
];

// Stable order so a company keeps its colour in every list (sidebar, overview, board).
const TICKER_ORDER = ["NVDA", "AMZN", "WMT", "GOOGL", "LLY", "XOM", "BRK.B", "GE", "NEE", "WELL", "LIN"];

export function badgeTint(ticker: string): string {
  const i = TICKER_ORDER.indexOf(ticker.toUpperCase());
  const index = i >= 0 ? i : [...ticker].reduce((a, ch) => a + ch.charCodeAt(0), 0);
  return BADGE_TINTS[index % BADGE_TINTS.length];
}
