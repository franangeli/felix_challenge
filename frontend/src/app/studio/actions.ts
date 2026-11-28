"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { STUDIO_COOKIE, login } from "@/lib/studio";

export type LoginState = { error: "wrong" | "rate" | "disabled" | "unknown" | null };

export async function loginAction(_prev: LoginState, form: FormData): Promise<LoginState> {
  const result = await login(String(form.get("password") ?? ""));
  if (!result.ok) {
    return { error: result.status === 401 ? "wrong" : result.status === 429 ? "rate" : result.status === 503 ? "disabled" : "unknown" };
  }
  (await cookies()).set(STUDIO_COOKIE, result.token, {
    httpOnly: true,
    sameSite: "lax",
    path: "/",
    expires: new Date(result.expiresAt * 1000),
  });
  redirect("/studio");
}

export async function logoutAction() {
  (await cookies()).delete(STUDIO_COOKIE);
  redirect("/studio/login");
}
