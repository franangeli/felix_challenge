// Runtime proxy to the FastAPI service. Keeps the browser on one origin and lets API_URL be set
// per environment at container start (no rebuild). Streams responses through (SSE for /api/ask/stream).
import type { NextRequest } from "next/server";

export const dynamic = "force-dynamic";

async function proxy(req: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
  const { path } = await params;
  const base = process.env.API_URL ?? "http://localhost:8000";
  const url = `${base}/api/${path.join("/")}${req.nextUrl.search}`;
  const init: RequestInit & { duplex?: "half" } = {
    method: req.method,
    headers: { "content-type": req.headers.get("content-type") ?? "application/json" },
    cache: "no-store",
  };
  if (req.method !== "GET" && req.method !== "HEAD") {
    init.body = await req.text();
  }
  try {
    const upstream = await fetch(url, init);
    return new Response(upstream.body, {
      status: upstream.status,
      headers: {
        "content-type": upstream.headers.get("content-type") ?? "application/json",
        "cache-control": "no-cache",
      },
    });
  } catch {
    return Response.json({ detail: "API unreachable. Is the `api` service running? (make ps)" }, { status: 502 });
  }
}

export { proxy as GET, proxy as POST };
