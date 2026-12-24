import { describe, expect, it } from "vitest";
import { LOCALES, PAGE_META, languageAlternates, localePath, splitLocalePath } from "./locales";
import { PERSONALITY_TYPES, neighbourTypes, typeFromSlug, typeLetters } from "./types-content";
import { CLIENT_EVENTS, FUNNEL_ORDER, SERVER_EVENTS, isClientEvent } from "./funnel-events";

describe("per-language addresses", () => {
  it("keeps English at the root and prefixes the others", () => {
    expect(localePath("en", "/")).toBe("/");
    expect(localePath("en", "/start")).toBe("/start");
    expect(localePath("ja", "/")).toBe("/ja");
    expect(localePath("zh-Hant", "/types/infj")).toBe("/zh-Hant/types/infj");
  });

  it("reads a prefixed address back", () => {
    expect(splitLocalePath("/ko/start")).toEqual(["ko", "/start"]);
    expect(splitLocalePath("/start")).toEqual(["en", "/start"]);
  });

  it("lists every language and a default in the hreflang set", () => {
    const languages = languageAlternates("/types");
    expect(Object.keys(languages).sort()).toEqual(["en", "ja", "ko", "x-default", "zh-Hant"]);
    expect(languages["x-default"]).toBe(languages.en);
  });

  it("has a title and description for every page in every language", () => {
    for (const locale of LOCALES) {
      const meta = PAGE_META[locale];
      for (const copy of [meta.home, meta.start, meta.types, meta.type("INFJ")]) {
        expect(copy.title).toBeTruthy();
        expect(copy.description).toBeTruthy();
      }
      expect(meta.type("ENTP").title).toContain("ENTP");
    }
  });
});

describe("type guide content", () => {
  it("has sixteen distinct types", () => {
    expect(new Set(PERSONALITY_TYPES).size).toBe(16);
  });

  it("only accepts real type slugs", () => {
    expect(typeFromSlug("infj")).toBe("INFJ");
    expect(typeFromSlug("abcd")).toBeNull();
  });

  it("gives every letter a gap badge", () => {
    for (const type of PERSONALITY_TYPES) {
      const letters = typeLetters(type);
      expect(letters).toHaveLength(4);
      for (const reading of letters) expect(reading.gap).toBeTruthy();
    }
    expect(typeLetters("INFP")[0].gap).toBe("undercover-introvert");
  });

  it("lists the four types one letter away", () => {
    expect(neighbourTypes("INFJ")).toEqual(["ENFJ", "ISFJ", "INTJ", "INFP"]);
  });
});

describe("funnel steps", () => {
  it("covers every event exactly once in the report order", () => {
    expect([...FUNNEL_ORDER].sort()).toEqual([...CLIENT_EVENTS, ...SERVER_EVENTS].sort());
  });

  it("only lets the browser report its own steps", () => {
    expect(isClientEvent("start_click")).toBe(true);
    expect(isClientEvent("answer_submitted")).toBe(false);
    expect(isClientEvent("anything")).toBe(false);
  });
});
