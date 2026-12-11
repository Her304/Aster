import type { Metadata } from "next";
import AsterApp from "@/components/home-app";
import { OG_LOCALES, PAGE_META, languageAlternates } from "@/lib/locales";

const copy = PAGE_META.en.home;

export const metadata: Metadata = {
  title: copy.title,
  description: copy.description,
  alternates: { canonical: "/", languages: languageAlternates("/") },
  openGraph: { title: copy.title, description: copy.description, url: "/", locale: OG_LOCALES.en },
};

export default function Home() {
  return <AsterApp />;
}
