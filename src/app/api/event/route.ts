import { NextResponse } from "next/server";
import { recordEvent } from "@/lib/funnel";
import { isClientEvent } from "@/lib/funnel-events";
import { clientKey, error, isCrossSite, isRateLimited } from "@/lib/http";

export const runtime = "nodejs";

/** Counts one funnel step sent by the page. Only the step's name is kept, as part of a daily total. */
export async function POST(request: Request) {
  if (isCrossSite(request)) return error("Cross-site request refused.", 403);
  if (isRateLimited(`event:${clientKey(request)}`, 30)) return new NextResponse(null, { status: 204 });
  const body = await request.json().catch(() => ({}));
  if (!isClientEvent(body?.event)) return error("Unknown event.");
  await recordEvent(body.event);
  return new NextResponse(null, { status: 204 });
}
