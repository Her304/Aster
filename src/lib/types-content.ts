import { OUTSIDE_BADGES, type Badge } from "./bloom";
import type { Dimension, PreferenceLetter } from "./scoring";

/**
 * The sixteen four-letter types, for the public type pages. Everything these
 * pages say comes from copy Aster already uses in its reports: the letter
 * names and the gap badges, which describe how a self-view and friends' view
 * can differ. Nothing here claims what a type is "really" like.
 */
export const PERSONALITY_TYPES = [
  "INTJ", "INTP", "ENTJ", "ENTP",
  "INFJ", "INFP", "ENFJ", "ENFP",
  "ISTJ", "ISFJ", "ESTJ", "ESFJ",
  "ISTP", "ISFP", "ESTP", "ESFP",
] as const;
export type PersonalityType = (typeof PERSONALITY_TYPES)[number];

/** "infj" (the address form) to "INFJ"; anything else is null. */
export function typeFromSlug(slug: string): PersonalityType | null {
  const upper = slug.toUpperCase();
  return (PERSONALITY_TYPES as readonly string[]).includes(upper) ? (upper as PersonalityType) : null;
}

export const typeSlug = (type: string) => type.toLowerCase();

const OPPOSITE: Readonly<Record<PreferenceLetter, PreferenceLetter>> = {
  E: "I", I: "E", S: "N", N: "S", T: "F", F: "T", J: "P", P: "J",
};

const DIMENSION_OF: Readonly<Record<PreferenceLetter, Dimension>> = {
  E: "EI", I: "EI", S: "SN", N: "SN", T: "TF", F: "TF", J: "JP", P: "JP",
};

export interface LetterReading {
  letter: PreferenceLetter;
  dimension: Dimension;
  /** The badge Aster gives when someone sees themselves with this letter but friends agree on the other. */
  gap: Badge;
}

/** Each letter of a type, with the gap badge that applies when friends agree on its opposite. */
export function typeLetters(type: PersonalityType): LetterReading[] {
  return (type.split("") as PreferenceLetter[]).map((letter) => ({
    letter,
    dimension: DIMENSION_OF[letter],
    gap: OUTSIDE_BADGES[`${letter}>${OPPOSITE[letter]}`],
  }));
}

/** Types one letter away, the ones friends most often land on instead. */
export function neighbourTypes(type: PersonalityType): PersonalityType[] {
  return type.split("").map((letter, index) => {
    const swapped = type.split("");
    swapped[index] = OPPOSITE[letter as PreferenceLetter];
    return swapped.join("") as PersonalityType;
  });
}
