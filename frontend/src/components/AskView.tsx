"use client";

import { AskPanel } from "@/components/AskPanel";
import { Stagger, StaggerItem } from "@/components/motion";
import { useI18n } from "@/i18n/client";

export function AskView({ q }: { q: string }) {
  const { t } = useI18n();
  return (
    <Stagger className="mx-auto max-w-3xl space-y-5" step={0.07}>
      <StaggerItem>
        <h1 className="font-display text-3xl font-bold md:text-4xl">{t.ask.title}</h1>
        <p className="mt-2 text-sm text-muted">{t.ask.subtitle}</p>
      </StaggerItem>
      <StaggerItem>
        <AskPanel initialQuestion={q} autoRun={Boolean(q)} showExamples />
      </StaggerItem>
    </Stagger>
  );
}
