import type { Metadata } from "next";
import { notFound } from "next/navigation";
import TypesPage from "@/components/types-page";
import { OG_LOCALES, PAGE_META, PREFIXED_LOCALES, isPrefixedLocale, languageAlternates, localePath } from "@/lib/locales";

type Props = { params: Promise<{ lang: string }> };

export const dynamicParams = false;

export function generateStaticParams() {
  return PREFIXED_LOCALES.map((lang) => ({ lang }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { lang } = await params;
  if (!isPrefixedLocale(lang)) return {};
  const copy = PAGE_META[lang].types;
  return {
    title: copy.title,
    description: copy.description,
    alternates: { canonical: localePath(lang, "/types"), languages: languageAlternates("/types") },
    openGraph: { title: copy.title, description: copy.description, url: localePath(lang, "/types"), locale: OG_LOCALES[lang] },
  };
}

export default async function LocalizedTypes({ params }: Props) {
  const { lang } = await params;
  if (!isPrefixedLocale(lang)) notFound();
  return <TypesPage locale={lang} />;
}
