import { PageTransition } from "@/components/motion";

// Templates re-mount on every navigation, so each route enters with the blur fade (ADR 0010).
export default function Template({ children }: { children: React.ReactNode }) {
  return <PageTransition>{children}</PageTransition>;
}
