import { NextResponse } from "next/server";
import { currentUser, isGuest } from "@/lib/accounts";
import { getSurveyByOwner } from "@/lib/bloom-data";

export const runtime = "nodejs";

export async function GET() {
  const user = await currentUser();
  if (!user) return NextResponse.json({ user: null, survey: null });
  const survey = await getSurveyByOwner(user.id);
  const guest = isGuest(user);
  return NextResponse.json({ user: { email: guest ? null : user.email, guest }, survey: survey ? { code: survey.code } : null });
}
