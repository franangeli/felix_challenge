import Link from "next/link";

export default function NotFound() {
  return (
    <div className="space-y-3">
      <h1 className="text-2xl font-bold">Not found</h1>
      <p className="text-muted">That company is not tracked. <Link href="/" className="text-accent">See all companies</Link>.</p>
    </div>
  );
}
