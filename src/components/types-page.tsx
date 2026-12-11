"use client";

import Link from "next/link";
import { useEffect } from "react";
import { BloomHeader } from "@/components/bloom/shared";
import { ArrowIcon } from "@/components/ui";
import { useBloomCopy } from "@/lib/bloom-i18n";
import { I18nProvider, useI18n, type TranslationKey } from "@/lib/i18n";
import { localePath, type Locale } from "@/lib/locales";
import type { Dimension, PreferenceLetter } from "@/lib/scoring";
import { track } from "@/lib/track";
import {
  PERSONALITY_TYPES,
  neighbourTypes,
  typeLetters,
  typeSlug,
  type PersonalityType,
} from "@/lib/types-content";

const AXIS_NAME: Readonly<Record<Dimension, TranslationKey>> = {
  EI: "results.social",
  SN: "results.information",
  TF: "results.decisions",
  JP: "results.structure",
};

const LETTER_NAME: Readonly<Record<PreferenceLetter, TranslationKey>> = {
  E: "results.extraverted",
  I: "results.introverted",
  S: "results.observant",
  N: "results.imaginative",
  T: "results.analytical",
  F: "results.valuesLed",
  J: "results.planned",
  P: "results.flexible",
};

function TypeGrid({ current }: { current?: PersonalityType }) {
  const { locale } = useI18n();
  return (
    <ul className="type-grid">
      {PERSONALITY_TYPES.map((type) => (
        <li key={type}>
          <Link
            href={localePath(locale, `/types/${typeSlug(type)}`)}
            aria-current={type === current ? "page" : undefined}
          >
            {type}
          </Link>
        </li>
      ))}
    </ul>
  );
}

function StartCard() {
  const { locale } = useI18n();
  const b = useBloomCopy();
  return (
    <section className="bloom-card type-cta">
      <h2>{b("types.ctaTitle")}</h2>
      <p>{b("types.ctaBody")}</p>
      <a className="button primary" href={localePath(locale, "/start")} onClick={() => track("start_click")}>
        {b("types.cta")}
        <ArrowIcon />
      </a>
    </section>
  );
}

function IndexBody() {
  const { t } = useI18n();
  const b = useBloomCopy();
  return (
    <div className="bloom-page types-page">
      <header className="types-intro">
        <span className="eyebrow">{b("types.eyebrow")}</span>
        <h1>{b("types.indexTitle")}</h1>
        <p>{b("types.indexLede")}</p>
      </header>
      <TypeGrid />
      <StartCard />
      <p className="types-disclaimer">{t("results.disclaimer")}</p>
    </div>
  );
}

function DetailBody({ type }: { type: PersonalityType }) {
  const { t, locale } = useI18n();
  const b = useBloomCopy();
  return (
    <div className="bloom-page types-page">
      <header className="types-intro">
        <Link className="eyebrow types-back" href={localePath(locale, "/types")}>{b("types.back")}</Link>
        <h1>{b("types.title", { type })}</h1>
        <p>{b("types.lede", { type })}</p>
      </header>
      <section className="bloom-card">
        <h2>{b("types.lettersTitle")}</h2>
        <ol className="type-letters">
          {typeLetters(type).map(({ letter, dimension, gap }) => (
            <li key={dimension}>
              <span className="type-letter" aria-hidden="true">{letter}</span>
              <div>
                <h3>
                  {t(LETTER_NAME[letter])}
                  <small>{t(AXIS_NAME[dimension])}</small>
                </h3>
                <p>
                  <span className="card-kicker">{b("types.gapLabel")}</span>
                  <strong>{b(`badge.${gap}`)}</strong>: {b(`badgeBody.${gap}`)}
                </p>
              </div>
            </li>
          ))}
        </ol>
      </section>
      <StartCard />
      <section className="bloom-card">
        <h2>{b("types.neighboursTitle")}</h2>
        <p>{b("types.neighboursBody", { type })}</p>
        <ul className="type-grid compact">
          {neighbourTypes(type).map((other) => (
            <li key={other}>
              <Link href={localePath(locale, `/types/${typeSlug(other)}`)}>{other}</Link>
            </li>
          ))}
        </ul>
      </section>
      <section className="types-all">
        <h2>{b("types.allTitle")}</h2>
        <TypeGrid current={type} />
      </section>
      <p className="types-disclaimer">{t("results.disclaimer")}</p>
    </div>
  );
}

/** The public type guide: one page listing every type, and one page per type. */
export default function TypesPage({ locale, type }: { locale?: Locale; type?: PersonalityType }) {
  useEffect(() => track("types_view"), []);
  const path = type ? `/types/${typeSlug(type)}` : "/types";
  return (
    <I18nProvider locale={locale} path={path}>
      <main className="app-shell bloom-shell">
        <BloomHeader />
        {type ? <DetailBody type={type} /> : <IndexBody />}
      </main>
    </I18nProvider>
  );
}
