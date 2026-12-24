import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterAll, beforeAll, describe, expect, it, vi } from "vitest";

vi.mock("next/headers", () => ({ cookies: async () => ({ get: () => undefined }) }));

const directory = mkdtempSync(join(tmpdir(), "aster-test-"));
let accounts: typeof import("./accounts");
let db: typeof import("./db");
let funnel: typeof import("./funnel");

beforeAll(async () => {
  delete process.env.DATABASE_URL;
  process.env.ASTER_DB_PATH = join(directory, "test.db");
  accounts = await import("./accounts");
  db = await import("./db");
  funnel = await import("./funnel");
});

afterAll(() => rmSync(directory, { recursive: true, force: true }));

async function giveSurvey(ownerId: string, code: string) {
  await db.execute("INSERT INTO surveys (id, code, owner_id, display_name, self_type) VALUES (?, ?, ?, ?, ?)", [
    `survey-${code}`,
    code,
    ownerId,
    "Mina",
    "INFJ",
  ]);
}

describe("guest surveys", () => {
  it("moves a guest's survey to a new account", async () => {
    const { user: guest } = await accounts.createGuest();
    expect(accounts.isGuest(guest)).toBe(true);
    await giveSurvey(guest.id, "guestone");
    const { user, guestSurvey } = await accounts.signIn("new@example.com", undefined, guest);
    expect(guestSurvey).toBe("moved");
    const owner = await db.queryOne<{ owner_id: string }>("SELECT owner_id FROM surveys WHERE code = ?", ["guestone"]);
    expect(owner?.owner_id).toBe(user.id);
    expect(await db.queryOne("SELECT 1 FROM users WHERE id = ?", [guest.id])).toBeFalsy();
  });

  it("keeps the account's own survey when it already has one", async () => {
    const { user: guest } = await accounts.createGuest();
    await giveSurvey(guest.id, "guesttwo");
    const { guestSurvey } = await accounts.signIn("new@example.com", undefined, guest);
    expect(guestSurvey).toBe("replaced");
    expect(await db.queryOne("SELECT 1 FROM surveys WHERE code = ?", ["guesttwo"])).toBeFalsy();
    expect(await db.queryOne("SELECT 1 FROM surveys WHERE code = ?", ["guestone"])).toBeTruthy();
  });
});

describe("funnel counts", () => {
  it("adds up each step for the day", async () => {
    await funnel.recordEvent("start_click");
    await funnel.recordEvent("start_click");
    await funnel.recordEvent("survey_created");
    const summary = await funnel.funnelSummary(28);
    const count = (event: string) => summary.totals.find((row) => row.event === event);
    expect(count("start_click")).toMatchObject({ count: 2, last7: 2 });
    expect(count("survey_created")).toMatchObject({ count: 1, last7: 1 });
    expect(count("home_view")).toMatchObject({ count: 0 });
  });
});
