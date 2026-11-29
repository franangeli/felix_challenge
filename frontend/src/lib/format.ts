import type { Locale } from "@/i18n";

const TAG: Record<Locale, string> = { en: "en-US", es: "es-419" };

/** "{n} things" -> fills {placeholders} from vars. */
export function fmt(template: string, vars: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (_, k) => String(vars[k] ?? ""));
}

export function num(n: number, locale: Locale, digits = 0): string {
  return new Intl.NumberFormat(TAG[locale], { maximumFractionDigits: digits, minimumFractionDigits: digits }).format(n);
}

export function signed(n: number, locale: Locale, digits = 2): string {
  return `${n > 0 ? "+" : ""}${num(n, locale, digits)}`;
}

export function relTime(iso: string | null, locale: Locale, now = Date.now()): string {
  if (!iso) return "—";
  const rtf = new Intl.RelativeTimeFormat(TAG[locale], { numeric: "auto", style: "short" });
  const secs = (new Date(iso).getTime() - now) / 1000;
  const abs = Math.abs(secs);
  if (abs < 3600) return rtf.format(Math.round(secs / 60), "minute");
  if (abs < 86400) return rtf.format(Math.round(secs / 3600), "hour");
  return rtf.format(Math.round(secs / 86400), "day");
}

export function weekday(isoDay: string, locale: Locale): string {
  return new Intl.DateTimeFormat(TAG[locale], { weekday: "narrow", timeZone: "UTC" }).format(new Date(`${isoDay}T00:00:00Z`));
}

export function dayMonth(isoDay: string, locale: Locale): string {
  return new Intl.DateTimeFormat(TAG[locale], { day: "numeric", month: "short", timeZone: "UTC" }).format(new Date(`${isoDay}T00:00:00Z`));
}

/** "1 day" / "3 days" (and Spanish), so templates never show "day(s)". */
export function daysLabel(n: number, locale: Locale): string {
  if (locale === "es") return n === 1 ? "1 día" : `${num(n, locale)} días`;
  return n === 1 ? "1 day" : `${num(n, locale)} days`;
}
