import { Activity, LayoutGrid, MessageCircleQuestion, type LucideIcon } from "lucide-react";
import type { Dictionary } from "@/i18n";

export type NavKey = keyof Pick<Dictionary["nav"], "overview" | "board" | "ask" | "reports" | "status">;

export interface NavItem {
  key: NavKey;
  href: string;
  icon: LucideIcon;
}

// Board and Reports join this list with their pages (tickets 18, 19).
export const NAV: NavItem[] = [
  { key: "overview", href: "/", icon: LayoutGrid },
  { key: "ask", href: "/ask", icon: MessageCircleQuestion },
  { key: "status", href: "/status", icon: Activity },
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

export function badgeTint(index: number): string {
  return BADGE_TINTS[index % BADGE_TINTS.length];
}
