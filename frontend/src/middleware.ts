import { NextResponse, type NextRequest } from "next/server";

// Agent Studio gate (ADR 0011): no session cookie -> 307 to the login page before anything renders.
// The token itself is verified by the API on every /api/studio call.
export function middleware(req: NextRequest) {
  if (req.nextUrl.pathname.startsWith("/studio/login")) return NextResponse.next();
  if (!req.cookies.get("studio_token")?.value) {
    return NextResponse.redirect(new URL("/studio/login", req.url));
  }
  return NextResponse.next();
}

export const config = { matcher: ["/studio", "/studio/:path*"] };
