import { LoginForm } from "@/components/studio/LoginForm";

export const dynamic = "force-dynamic";

export default async function StudioLogin({ searchParams }: { searchParams: Promise<{ expired?: string }> }) {
  const { expired } = await searchParams;
  return <LoginForm expired={Boolean(expired)} />;
}
