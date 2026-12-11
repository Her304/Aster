import type { Metadata } from "next";
import { notFound } from "next/navigation";
import AsterApp from "@/components/home-app";
import { OG_LOCALES, PAGE_META, PREFIXED_LOCALES, isPrefixedLocale, languageAlternates, localePath } from "@/lib/locales";

type Props = { params: Promise<{ lang: string }> };

/** Only the three language prefixes exist; any other first segment is a 404. */
export const dynamicParams = false;

export function generateStaticParams() {
  return PREFIXED_LOCALES.map((lang) => ({ lang }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { lang } = await params;
  if (!isPrefixedLocale(lang)) return {};
  const copy = PAGE_META[lang].home;
  return {
    title: copy.title,
    description: copy.description,
    alternates: { canonical: localePath(lang, "/"), languages: languageAlternates("/") },
    openGraph: { title: copy.title, description: copy.description, url: localePath(lang, "/"), locale: OG_LOCALES[lang] },
  };
}

export default async function LocalizedHome({ params }: Props) {
  const { lang } = await params;
  if (!isPrefixedLocale(lang)) notFound();
  return <AsterApp locale={lang} />;
}
