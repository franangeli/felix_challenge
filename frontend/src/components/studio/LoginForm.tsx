"use client";

import { useActionState } from "react";
import { motion } from "motion/react";
import { Lock, Workflow } from "lucide-react";
import { EASE_FELIX } from "@/components/motion";
import { useI18n } from "@/i18n/client";
import { loginAction, type LoginState } from "@/app/studio/actions";

export function LoginForm({ expired }: { expired: boolean }) {
  const { t } = useI18n();
  const [state, action, pending] = useActionState<LoginState, FormData>(loginAction, { error: null });
  const message = state.error ? t.studio[state.error] : expired ? t.studio.expired : null;
  return (
    <div className="flex min-h-[60dvh] items-center justify-center">
      <motion.form
        action={action}
        initial={{ opacity: 0, y: 12, scale: 0.98 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.5, ease: EASE_FELIX }}
        className="w-full max-w-sm rounded-[var(--radius-xl)] border border-line bg-white p-7 shadow-[var(--shadow-soft)]"
      >
        <span className="inline-flex h-12 w-12 items-center justify-center rounded-[var(--radius-md)] bg-slate text-lime">
          <Workflow size={22} />
        </span>
        <h1 className="mt-5 font-display text-2xl font-bold">{t.studio.loginTitle}</h1>
        <p className="mt-2 text-sm text-muted">{t.studio.loginBody}</p>
        <label className="mt-6 block text-xs font-semibold text-slate-70" htmlFor="password">
          {t.studio.password}
        </label>
        <div className="mt-1.5 flex items-center gap-2 rounded-full border border-line bg-linen px-4 focus-within:border-evergreen">
          <Lock size={16} className="text-muted" />
          <input id="password" name="password" type="password" autoFocus required autoComplete="current-password" className="h-11 w-full bg-transparent text-sm outline-none" />
        </div>
        {message && (
          <motion.p initial={{ opacity: 0, y: -4 }} animate={{ opacity: 1, y: 0 }} className="mt-3 text-sm text-neg" role="alert">
            {message}
          </motion.p>
        )}
        <button
          type="submit"
          disabled={pending}
          className="mt-5 h-11 w-full rounded-full bg-lime text-sm font-semibold text-slate transition-transform duration-200 ease-[var(--ease-felix)] hover:-translate-y-0.5 disabled:opacity-60"
        >
          {t.studio.enter}
        </button>
      </motion.form>
    </div>
  );
}
