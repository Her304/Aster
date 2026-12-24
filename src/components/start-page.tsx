"use client";

import { useEffect } from "react";
import { BloomHeader } from "@/components/bloom/shared";
import { SelfStart } from "@/components/self-start";
import { I18nProvider } from "@/lib/i18n";
import type { Locale } from "@/lib/locales";
import { track } from "@/lib/track";

/** Step one of a Bloom survey: the starter's own view, from four ticked letters or the 16-question test. */
export default function StartPage({ locale }: { locale?: Locale }) {
  useEffect(() => track("start_view"), []);
  return (
    <I18nProvider locale={locale} path="/start">
      <main className="app-shell bloom-shell start-shell">
        <BloomHeader />
        <SelfStart />
      </main>
    </I18nProvider>
  );
}
