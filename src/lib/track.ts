import type { ClientEvent } from "./funnel-events";

/**
 * Counts one step of the funnel. Fire-and-forget: it never delays the page
 * and failures are ignored. Only the step's name is sent.
 */
export function track(event: ClientEvent) {
  if (typeof window === "undefined") return;
  const body = JSON.stringify({ event });
  try {
    if (navigator.sendBeacon?.("/api/event", new Blob([body], { type: "application/json" }))) return;
  } catch {
    // Fall through to fetch.
  }
  void fetch("/api/event", { method: "POST", body, keepalive: true, headers: { "Content-Type": "application/json" } }).catch(() => undefined);
}
