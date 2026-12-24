import type { Metadata } from "next";
import { notFound } from "next/navigation";
import TypesPage from "@/components/types-page";
import { OG_LOCALES, PAGE_META, PREFIXED_LOCALES, isPrefixedLocale, languageAlternates, localePath } from "@/lib/locales";
import { PERSONALITY_TYPES, typeFromSlug, typeSlug } from "@/lib/types-content";

type Props = { params: Promise<{ lang: string; type: string }> };

export const dynamicParams = false;

export function generateStaticParams() {
  return PREFIXED_LOCALES.flatMap((lang) => PERSONALITY_TYPES.map((type) => ({ lang, type: typeSlug(type) })));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { lang, type: slug } = await params;
  const type = typeFromSlug(slug);
  if (!isPrefixedLocale(lang) || !type) return {};
  const copy = PAGE_META[lang].type(type);
  const path = `/types/${typeSlug(type)}`;
  return {
    title: copy.title,
    description: copy.description,
    alternates: { canonical: localePath(lang, path), languages: languageAlternates(path) },
    openGraph: { title: copy.title, description: copy.description, url: localePath(lang, path), locale: OG_LOCALES[lang] },
  };
}

export default async function LocalizedTypeGuide({ params }: Props) {
  const { lang, type: slug } = await params;
  const type = typeFromSlug(slug);
  if (!isPrefixedLocale(lang) || !type) notFound();
  return <TypesPage locale={lang} type={type} />;
}
