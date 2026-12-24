import type { Metadata } from "next";
import StartPage from "@/components/start-page";
import { OG_LOCALES, PAGE_META, languageAlternates } from "@/lib/locales";

const copy = PAGE_META.en.start;

export const metadata: Metadata = {
  title: copy.title,
  description: copy.description,
  alternates: { canonical: "/start", languages: languageAlternates("/start") },
  openGraph: { title: copy.title, description: copy.description, url: "/start", locale: OG_LOCALES.en },
};

export default function Start() {
  return <StartPage />;
}
