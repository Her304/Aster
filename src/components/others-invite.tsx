"use client";

import { ArrowIcon } from "@/components/ui";
import { useBloomCopy } from "@/lib/bloom-i18n";
import { useI18n } from "@/lib/i18n";
import { localePath } from "@/lib/locales";
import { track } from "@/lib/track";

/**
 * The home page's first tab: the open-link survey, Aster's quickest way in.
 * Friends answer sixteen questions in about two minutes, so it leads, and the
 * 50-question private room sits in the tabs beside it. The first step lives on /start.
 */
export function OneLinkEntry() {
  const { locale } = useI18n();
  const b = useBloomCopy();
  return (
    <div className="entry-content one-link-entry">
      <div>
        <span className="card-kicker">{b("invite.eyebrow")}</span>
        <h2>{b("invite.title")}</h2>
      </div>
      <ol className="others-invite-steps one-link-steps">
        <li><span>1</span>{b("invite.step1")}</li>
        <li><span>2</span>{b("invite.step2")}</li>
        <li><span>3</span>{b("invite.step3")}</li>
      </ol>
      <a className="button primary wide" href={localePath(locale, "/start")} onClick={() => track("start_click")}>
        {b("invite.cta")} <ArrowIcon />
      </a>
      <p className="privacy-micro">{b("invite.note")}</p>
    </div>
  );
}
