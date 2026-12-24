import type { Metadata } from "next";
import TypesPage from "@/components/types-page";
import { PAGE_META, languageAlternates } from "@/lib/locales";

const copy = PAGE_META.en.types;

export const metadata: Metadata = {
  title: copy.title,
  description: copy.description,
  alternates: { canonical: "/types", languages: languageAlternates("/types") },
  openGraph: { title: copy.title, description: copy.description, url: "/types" },
};

export default function Types() {
  return <TypesPage />;
}
