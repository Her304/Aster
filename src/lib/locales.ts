/**
 * Languages and public addresses, kept free of React so server pages,
 * metadata files and client components can all import it.
 *
 * English lives at the bare path ("/", "/start"); every other language has
 * its own prefix ("/ja", "/ja/start") so search engines can find and list
 * each version, as Google recommends for multilingual sites.
 */

export type Locale = "en" | "zh-Hant" | "ja" | "ko";

export const LOCALES: readonly Locale[] = ["en", "zh-Hant", "ja", "ko"];

/** Languages served under their own path prefix. English is the bare path. */
export const PREFIXED_LOCALES = ["zh-Hant", "ja", "ko"] as const;
export type PrefixedLocale = (typeof PREFIXED_LOCALES)[number];

export function isLocale(value: unknown): value is Locale {
  return value === "en" || value === "zh-Hant" || value === "ja" || value === "ko";
}

export function isPrefixedLocale(value: unknown): value is PrefixedLocale {
  return value === "zh-Hant" || value === "ja" || value === "ko";
}

/** The address of a public page in a language: localePath("ja", "/start") is "/ja/start". */
export function localePath(locale: Locale, path: string): string {
  const clean = path === "" ? "/" : path.startsWith("/") ? path : `/${path}`;
  if (locale === "en") return clean;
  return clean === "/" ? `/${locale}` : `/${locale}${clean}`;
}

/** Splits "/ja/start" into ["ja", "/start"]; an unprefixed path is English. */
export function splitLocalePath(pathname: string): [Locale, string] {
  const [, first, ...rest] = pathname.split("/");
  if (isPrefixedLocale(first)) return [first, `/${rest.join("/")}`];
  return ["en", pathname || "/"];
}

/**
 * The site's public origin, used for absolute links in the sitemap, robots
 * file and share previews. Set NEXT_PUBLIC_SITE_URL at build time if the
 * site moves; the default is the domain Aster's email is sent from.
 */
export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL || "https://astereve.net").replace(/\/+$/, "");

/** hreflang alternates for a public page, for metadata and the sitemap. */
export function languageAlternates(path: string): Record<string, string> {
  return {
    en: localePath("en", path),
    "zh-Hant": localePath("zh-Hant", path),
    ja: localePath("ja", path),
    ko: localePath("ko", path),
    "x-default": localePath("en", path),
  };
}

/** Open Graph locale codes. */
export const OG_LOCALES: Readonly<Record<Locale, string>> = {
  en: "en_GB",
  "zh-Hant": "zh_TW",
  ja: "ja_JP",
  ko: "ko_KR",
};

interface PageCopy {
  title: string;
  description: string;
}

/** Titles and descriptions for the public pages, in each language. */
export const PAGE_META: Readonly<Record<Locale, { home: PageCopy; start: PageCopy; types: PageCopy; type: (type: string) => PageCopy }>> = {
  en: {
    home: {
      title: "Aster — See yourself through your friends",
      description:
        "Share one link and find out how the people who know you best see your personality type. Friends answer sixteen quick questions without an account.",
    },
    start: {
      title: "How do you see yourself? · Aster",
      description: "Tick your four letters or take the 16-question test, then ask everyone how they see you.",
    },
    types: {
      title: "How do friends see each personality type? · Aster",
      description:
        "All sixteen MBTI-style types: what each letter means, and the gaps that can show up between how you see yourself and how your friends see you.",
    },
    type: (type) => ({
      title: `${type}: how do your friends see you? · Aster`,
      description: `You might call yourself ${type}. See what each letter means, the gaps friends can notice, and ask them with one link.`,
    }),
  },
  "zh-Hant": {
    home: {
      title: "Aster — 透過朋友看見自己",
      description: "分享一個連結，看看最了解你的人眼中的你是哪種性格類型。朋友無需帳號，就能回答十六個簡短問題。",
    },
    start: {
      title: "你怎麼看自己？· Aster",
      description: "勾選你的四個字母，或做 16 題測驗，再問問大家怎麼看你。",
    },
    types: {
      title: "朋友眼中的十六種性格類型 · Aster",
      description: "MBTI 風格的十六種類型：每個字母代表什麼，以及你眼中的自己和朋友眼中的你之間可能出現的落差。",
    },
    type: (type) => ({
      title: `${type}：朋友眼中的你是怎樣？· Aster`,
      description: `你也許認為自己是 ${type}。看看每個字母的意思、朋友可能察覺的落差，再用一個連結問問他們。`,
    }),
  },
  ja: {
    home: {
      title: "Aster — 友だちの目に映る自分を知る",
      description:
        "リンクをひとつ共有するだけで、あなたをよく知る人たちがあなたの性格タイプをどう見ているかがわかります。友だちはアカウントなしで16の短い質問に答えられます。",
    },
    start: {
      title: "自分をどう見ていますか？· Aster",
      description: "4つの文字を選ぶか16問のテストに答えて、みんながあなたをどう見ているか聞いてみましょう。",
    },
    types: {
      title: "16の性格タイプは友だちにどう見えている？· Aster",
      description: "MBTI風の16タイプ：それぞれの文字の意味と、自分の見方と友だちの見方のあいだに生まれうるずれ。",
    },
    type: (type) => ({
      title: `${type}：友だちにはどう見えている？· Aster`,
      description: `自分は ${type} だと思っていても、友だちの見方は違うかもしれません。文字の意味と生まれうるずれを知り、リンクひとつで聞いてみましょう。`,
    }),
  },
  ko: {
    home: {
      title: "Aster — 친구의 눈으로 나를 보다",
      description: "링크 하나만 공유하면 나를 잘 아는 사람들이 내 성격 유형을 어떻게 보는지 알 수 있어요. 친구는 계정 없이 짧은 질문 16개에 답해요.",
    },
    start: {
      title: "나는 나를 어떻게 볼까? · Aster",
      description: "네 글자를 고르거나 16문항 테스트를 하고, 모두가 나를 어떻게 보는지 물어보세요.",
    },
    types: {
      title: "친구들은 16가지 성격 유형을 어떻게 볼까? · Aster",
      description: "MBTI 스타일의 16가지 유형: 각 글자의 의미와, 내가 보는 나와 친구가 보는 나 사이에 생길 수 있는 차이.",
    },
    type: (type) => ({
      title: `${type}: 친구들은 나를 어떻게 볼까? · Aster`,
      description: `스스로 ${type}라고 생각할 수 있어요. 각 글자의 의미와 친구들이 알아챌 수 있는 차이를 보고, 링크 하나로 물어보세요.`,
    }),
  },
};
