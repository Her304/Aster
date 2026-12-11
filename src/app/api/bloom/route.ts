import { randomUUID } from "node:crypto";
import { NextResponse, after } from "next/server";
import { accountCookie, createGuest, currentUser, currentVisitor, isGuest, type UserRow } from "@/lib/accounts";
import { THRESHOLDS, countFlowers, flowerFor, gapBadges, isPersonalityType, parseAnswers, parseTiebreaks, readAxes, responseSimilarity, scoreBloom } from "@/lib/bloom";
import {
  getSurveyByOwner,
  insertResponse,
  isoTime,
  listResponses,
  ownerSelfAnswers,
  respondentAnswers,
  surveyBoard,
  surveyCode,
} from "@/lib/bloom-data";
import { execute, queryOne, transaction } from "@/lib/db";
import { recordEvent } from "@/lib/funnel";
import { cleanNickname, clientKey, error, isCrossSite, isRateLimited } from "@/lib/http";
import { mailLocale } from "@/lib/mailer";

export const runtime = "nodejs";

export async function GET() {
  const user = await currentUser();
  if (!user) return error("Sign in first.", 401);
  const survey = await getSurveyByOwner(user.id);
  const account = { email: isGuest(user) ? null : user.email, guest: isGuest(user) };
  if (!survey) return NextResponse.json({ user: account, survey: null });
  const [responses, board, self, answers] = await Promise.all([
    listResponses(survey.id),
    surveyBoard(survey.id),
    ownerSelfAnswers(survey.id),
    respondentAnswers(survey.id),
  ]);
  return NextResponse.json({
    user: account,
    survey: {
      code: survey.code,
      displayName: survey.display_name,
      selfType: survey.self_type,
      status: survey.status,
      boardPublic: Boolean(survey.board_public),
      notify: Boolean(survey.notify),
      createdAt: isoTime(survey.created_at),
      selfAnswered: Boolean(self),
    },
    board,
    badges: gapBadges(readAxes(survey.self_type, board), board.total),
    flowers: board.total >= THRESHOLDS.flowers ? countFlowers(survey.self_type, [...answers.values()]) : null,
    responses: responses.map((response) => ({
      id: response.id,
      name: response.respondent_name,
      relation: response.relation,
      type: response.result_type,
      flower: board.total >= THRESHOLDS.flowers ? flowerFor(responseSimilarity(survey.self_type, answers.get(response.id) ?? {})) : null,
      signedIn: Boolean(response.user_id),
      submittedAt: isoTime(response.submitted_at),
    })),
  });
}

/**
 * Creates the survey. Without a session, `guest: true` creates it for a new
 * guest, so the starter gets their link before giving an email; they can
 * save it to an email address from their survey page. Guests can't ask for
 * milestone emails, since there is nowhere to send them.
 */
export async function POST(request: Request) {
  if (isCrossSite(request)) return error("Cross-site request refused.", 403);
  const body = await request.json().catch(() => ({}));
  let user: UserRow | undefined = await currentUser();
  if (!user && body.guest !== true) return error("Sign in first.", 401);
  const displayName = cleanNickname(body.displayName);
  if (!displayName) return error("Choose a name between 2 and 24 characters.");
  if (!isPersonalityType(body.selfType)) return error("Pick one letter on each of the four axes.");

  let guestSession: string | undefined;
  if (!user) {
    if (body.notify) return error("Add your email first to get emails.", 400);
    if (isRateLimited(`guest:${clientKey(request)}`, 5, 60 * 60_000)) return error("Too many new surveys from here. Please try again later.", 429);
    const guest = await createGuest();
    user = guest.user;
    guestSession = guest.sessionToken;
  }
  const owner = user;

  let selfAnswers = null;
  if (body.selfAnswers !== undefined && body.selfAnswers !== null) {
    selfAnswers = parseAnswers(body.selfAnswers);
    if (!selfAnswers) return error("Your own answers are incomplete.");
    if (!scoreBloom(selfAnswers, parseTiebreaks(body.selfTiebreaks)).type) return error("Settle the either-or questions first.");
  }

  let issue: NextResponse | undefined;
  let code = "";
  await transaction(async (database) => {
    if (await database.get("SELECT 1 FROM surveys WHERE owner_id = ?", [owner.id])) {
      issue = error("This account already has a survey.", 409);
      return;
    }
    code = surveyCode();
    while (await database.get("SELECT 1 FROM surveys WHERE code = ?", [code])) code = surveyCode();
    const surveyId = randomUUID();
    await database.run(
      "INSERT INTO surveys (id, code, owner_id, display_name, self_type, notify, locale) VALUES (?, ?, ?, ?, ?, ?, ?)",
      [surveyId, code, owner.id, displayName, body.selfType, body.notify && !isGuest(owner) ? 1 : 0, mailLocale(body.locale)],
    );
    if (selfAnswers) {
      await insertResponse(database, {
        surveyId,
        visitorId: null,
        userId: owner.id,
        isOwner: true,
        name: displayName,
        relation: "other",
        type: scoreBloom(selfAnswers, parseTiebreaks(body.selfTiebreaks)).type!,
        answers: selfAnswers,
      });
    }
  });
  if (issue) return issue;

  // Someone who answered a friend's survey from this browser, now starting their own.
  const visitor = await currentVisitor();
  const answeredBefore = visitor
    ? await queryOne("SELECT 1 FROM survey_responses WHERE visitor_id = ? AND is_owner = 0", [visitor.id])
    : undefined;
  after(async () => {
    await recordEvent("survey_created");
    if (answeredBefore) await recordEvent("respondent_started_own");
  });

  const response = NextResponse.json({ code, guest: isGuest(owner) });
  if (guestSession) response.cookies.set(accountCookie(guestSession));
  return response;
}

export async function PATCH(request: Request) {
  if (isCrossSite(request)) return error("Cross-site request refused.", 403);
  const user = await currentUser();
  if (!user) return error("Sign in first.", 401);
  const survey = await getSurveyByOwner(user.id);
  if (!survey) return error("Create your survey first.", 404);
  const body = await request.json().catch(() => ({}));

  if (body.status !== undefined) {
    if (body.status !== "open" && body.status !== "closed") return error("Unknown status.");
    await execute("UPDATE surveys SET status = ? WHERE id = ?", [body.status, survey.id]);
  }
  if (body.boardPublic !== undefined) {
    await execute("UPDATE surveys SET board_public = ? WHERE id = ?", [body.boardPublic ? 1 : 0, survey.id]);
  }
  if (body.notify !== undefined) {
    if (body.notify && isGuest(user)) return error("Add your email first to get emails.", 400);
    await execute("UPDATE surveys SET notify = ?, locale = ? WHERE id = ?", [body.notify ? 1 : 0, mailLocale(body.locale), survey.id]);
  }
  if (body.selfType !== undefined) {
    if (!isPersonalityType(body.selfType)) return error("Pick one letter on each of the four axes.");
    await execute("UPDATE surveys SET self_type = ? WHERE id = ?", [body.selfType, survey.id]);
  }
  if (body.displayName !== undefined) {
    const displayName = cleanNickname(body.displayName);
    if (!displayName) return error("Choose a name between 2 and 24 characters.");
    await execute("UPDATE surveys SET display_name = ? WHERE id = ?", [displayName, survey.id]);
  }
  return NextResponse.json({ ok: true });
}

/** Deletes the survey and every answer to it; the account stays. */
export async function DELETE(request: Request) {
  if (isCrossSite(request)) return error("Cross-site request refused.", 403);
  const user = await currentUser();
  if (!user) return error("Sign in first.", 401);
  await execute("DELETE FROM surveys WHERE owner_id = ?", [user.id]);
  return NextResponse.json({ ok: true });
}
