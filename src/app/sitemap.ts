import type { MetadataRoute } from "next";
import { LOCALES, SITE_URL, languageAlternates, localePath } from "@/lib/locales";
import { PERSONALITY_TYPES } from "@/lib/types-content";

/** Every public page, in each language, with its hreflang alternates. */
export default function sitemap(): MetadataRoute.Sitemap {
  const pages: Array<{ path: string; priority: number }> = [
    { path: "/", priority: 1 },
    { path: "/start", priority: 0.8 },
    { path: "/types", priority: 0.7 },
    ...PERSONALITY_TYPES.map((type) => ({ path: `/types/${type.toLowerCase()}`, priority: 0.6 })),
  ];
  const absolute = (path: string) => `${SITE_URL}${path}`;
  return pages.flatMap(({ path, priority }) => {
    const languages = Object.fromEntries(
      Object.entries(languageAlternates(path)).map(([lang, href]) => [lang, absolute(href)]),
    );
    return LOCALES.map((locale) => ({
      url: absolute(localePath(locale, path)),
      changeFrequency: "monthly" as const,
      priority,
      alternates: { languages },
    }));
  });
}
