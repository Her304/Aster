import type { Metadata } from "next";
import { notFound } from "next/navigation";
import StartPage from "@/components/start-page";
import { OG_LOCALES, PAGE_META, PREFIXED_LOCALES, isPrefixedLocale, languageAlternates, localePath } from "@/lib/locales";

type Props = { params: Promise<{ lang: string }> };

export const dynamicParams = false;

export function generateStaticParams() {
  return PREFIXED_LOCALES.map((lang) => ({ lang }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { lang } = await params;
  if (!isPrefixedLocale(lang)) return {};
  const copy = PAGE_META[lang].start;
  return {
    title: copy.title,
    description: copy.description,
    alternates: { canonical: localePath(lang, "/start"), languages: languageAlternates("/start") },
    openGraph: { title: copy.title, description: copy.description, url: localePath(lang, "/start"), locale: OG_LOCALES[lang] },
  };
}

export default async function LocalizedStart({ params }: Props) {
  const { lang } = await params;
  if (!isPrefixedLocale(lang)) notFound();
  return <StartPage locale={lang} />;
}
