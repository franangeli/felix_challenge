"use client";

// Motion primitives (ADR 0010): the patterns of the reference recording with Felix's easing.
// MotionConfig reducedMotion="user" turns transforms off when the OS asks for reduced motion.

import clsx from "clsx";
import { AnimatePresence, MotionConfig, motion, type Variants } from "motion/react";

export const EASE_FELIX = [0.16, 1, 0.3, 1] as const;

export function MotionRoot({ children }: { children: React.ReactNode }) {
  return (
    <MotionConfig reducedMotion="user" transition={{ duration: 0.45, ease: EASE_FELIX }}>
      {children}
    </MotionConfig>
  );
}

/** Route enter: fade in from a light blur and a small rise. */
export function PageTransition({ children }: { children: React.ReactNode }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 6, filter: "blur(8px)" }}
      animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
      transition={{ duration: 0.35, ease: EASE_FELIX }}
    >
      {children}
    </motion.div>
  );
}

const container: Variants = {
  hidden: {},
  show: (step: number = 0.05) => ({ transition: { staggerChildren: step, delayChildren: 0.04 } }),
};

const item: Variants = {
  hidden: { opacity: 0, y: 8 },
  show: { opacity: 1, y: 0, transition: { duration: 0.5, ease: EASE_FELIX } },
};

/** Children wrapped in <StaggerItem> enter one after another (~50 ms apart). */
export function Stagger({
  children,
  className,
  step = 0.05,
  as = "div",
}: {
  children: React.ReactNode;
  className?: string;
  step?: number;
  as?: "div" | "ul" | "section";
}) {
  const Comp = motion[as];
  return (
    <Comp className={className} variants={container} custom={step} initial="hidden" animate="show">
      {children}
    </Comp>
  );
}

export function StaggerItem({
  children,
  className,
  as = "div",
  layout = false,
}: {
  children: React.ReactNode;
  className?: string;
  as?: "div" | "li" | "article";
  layout?: boolean;
}) {
  const Comp = motion[as];
  return (
    <Comp className={className} variants={item} layout={layout}>
      {children}
    </Comp>
  );
}

/** A bar that grows from its baseline. `value` is 0..1 of the track. */
export function GrowBar({
  value,
  className,
  direction = "vertical",
  delay = 0,
  children,
}: {
  value: number;
  className?: string;
  direction?: "vertical" | "horizontal";
  delay?: number;
  children?: React.ReactNode;
}) {
  const v = Math.max(0, Math.min(1, value));
  const vertical = direction === "vertical";
  return (
    <motion.div
      className={clsx(className, vertical ? "absolute inset-x-0 bottom-0" : "absolute inset-y-0 left-0")}
      initial={vertical ? { height: "0%" } : { width: "0%" }}
      animate={vertical ? { height: `${v * 100}%` } : { width: `${v * 100}%` }}
      transition={{ duration: 0.7, ease: EASE_FELIX, delay }}
    >
      {children}
    </motion.div>
  );
}

/** Cross-fades a value when it changes (numbers on metric switch). */
export function SwapNumber({ value, className }: { value: React.ReactNode; className?: string }) {
  return (
    <span className={clsx("relative inline-block", className)}>
      <AnimatePresence mode="popLayout" initial={false}>
        <motion.span
          key={String(value)}
          className="inline-block"
          initial={{ opacity: 0, y: 6, filter: "blur(4px)" }}
          animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
          exit={{ opacity: 0, y: -6, filter: "blur(4px)" }}
          transition={{ duration: 0.3, ease: EASE_FELIX }}
        >
          {value}
        </motion.span>
      </AnimatePresence>
    </span>
  );
}

/** Shape placeholder while data loads. */
export function Skeleton({ className }: { className?: string }) {
  return <div className={clsx("animate-pulse rounded-md bg-stone", className)} aria-hidden />;
}
