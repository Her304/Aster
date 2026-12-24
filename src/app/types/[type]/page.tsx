import type { Metadata } from "next";
import { notFound } from "next/navigation";
import TypesPage from "@/components/types-page";
import { PAGE_META, languageAlternates } from "@/lib/locales";
import { PERSONALITY_TYPES, typeFromSlug, typeSlug } from "@/lib/types-content";

type Props = { params: Promise<{ type: string }> };

export const dynamicParams = false;

export function generateStaticParams() {
  return PERSONALITY_TYPES.map((type) => ({ type: typeSlug(type) }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const type = typeFromSlug((await params).type);
  if (!type) return {};
  const copy = PAGE_META.en.type(type);
  const path = `/types/${typeSlug(type)}`;
  return {
    title: copy.title,
    description: copy.description,
    alternates: { canonical: path, languages: languageAlternates(path) },
    openGraph: { title: copy.title, description: copy.description, url: path },
  };
}

export default async function TypeGuide({ params }: Props) {
  const type = typeFromSlug((await params).type);
  if (!type) notFound();
  return <TypesPage type={type} />;
}
