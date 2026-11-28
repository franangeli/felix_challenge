import { cookies } from "next/headers";
import { redirect } from "next/navigation";

export const STUDIO_COOKIE = "studio_token";

const base = () => process.env.API_URL ?? "http://localhost:8000";

/** Server-side fetch to /api/studio/* with the session token; redirects to login on 401. */
export async function studioGet<T>(path: string): Promise<T> {
  const token = (await cookies()).get(STUDIO_COOKIE)?.value;
  if (!token) redirect("/studio/login");
  const res = await fetch(`${base()}/api/studio${path}`, { cache: "no-store", headers: { "x-studio-token": token } });
  if (res.status === 401) redirect("/studio/login?expired=1");
  if (!res.ok) throw new Error(`Studio API ${path} -> ${res.status}`);
  return res.json() as Promise<T>;
}

export async function studioEnabled(): Promise<boolean> {
  try {
    const res = await fetch(`${base()}/api/studio/status`, { cache: "no-store" });
    return res.ok && (await res.json()).enabled === true;
  } catch {
    return false;
  }
}

export async function login(password: string): Promise<{ ok: true; token: string; expiresAt: number } | { ok: false; status: number }> {
  const res = await fetch(`${base()}/api/studio/login`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ password }),
    cache: "no-store",
  });
  if (!res.ok) return { ok: false, status: res.status };
  const body = await res.json();
  return { ok: true, token: body.token, expiresAt: body.expires_at };
}
