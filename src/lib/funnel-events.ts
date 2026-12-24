/**
 * The steps of the growth funnel Aster counts. Only a daily total per step is
 * stored: no names, addresses, cookies or anything else about the person.
 */
export const CLIENT_EVENTS = [
  "home_view",
  "start_click",
  "start_view",
  "types_view",
  "link_shared",
  "card_shared",
  "make_own_click",
] as const;

export const SERVER_EVENTS = [
  "survey_created",
  "respondent_started_own",
  "answer_submitted",
  "guest_saved",
  "room_created",
] as const;

export type ClientEvent = (typeof CLIENT_EVENTS)[number];
export type ServerEvent = (typeof SERVER_EVENTS)[number];
export type FunnelEvent = ClientEvent | ServerEvent;

/** In funnel order, for the admin console. */
export const FUNNEL_ORDER: readonly FunnelEvent[] = [
  "home_view",
  "types_view",
  "start_click",
  "start_view",
  "survey_created",
  "guest_saved",
  "link_shared",
  "card_shared",
  "answer_submitted",
  "make_own_click",
  "respondent_started_own",
  "room_created",
];

export function isClientEvent(value: unknown): value is ClientEvent {
  return typeof value === "string" && (CLIENT_EVENTS as readonly string[]).includes(value);
}
