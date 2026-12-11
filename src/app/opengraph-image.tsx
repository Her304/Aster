import { ImageResponse } from "next/og";
import { asterMark, fontStacks, palette, shareFonts } from "@/lib/share-image";

export const alt = "Aster: ask everyone how they see you";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

/**
 * The preview shown when the home page (or any page without its own image)
 * is pasted into a chat or posted. Survey links have their own, with the
 * person's name.
 */
export default async function Image() {
  const headline = "How do your friends see you?";
  const detail = "Share one link · sixteen quick questions · no account to answer";
  const footer = "See yourself in full bloom.";
  const { serifStack, sansStack } = fontStacks(`${headline}${detail}${footer}Aster`);
  const [mark, fonts] = await Promise.all([asterMark(), shareFonts(headline, `${detail}${footer}Aster`)]);

  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", background: palette.paper, padding: 72, fontFamily: sansStack }}>
        <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", flex: 1 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 16, color: palette.ink, fontSize: 34 }}>
            <img src={mark} width={56} height={56} alt="" />
            Aster
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
            <div style={{ display: "flex", fontFamily: serifStack, fontSize: 84, lineHeight: 1.05, color: palette.ink, letterSpacing: -2, maxWidth: 820 }}>
              {headline}
            </div>
            <div style={{ fontSize: 30, color: palette.fern }}>{detail}</div>
          </div>
          <div style={{ display: "flex", fontSize: 28, color: palette.inkSoft }}>{footer}</div>
        </div>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "center", width: 240 }}>
          <div style={{ width: 220, height: 220, borderRadius: 110, background: palette.lilac, display: "flex", alignItems: "center", justifyContent: "center" }}>
            <img src={mark} width={170} height={170} alt="" />
          </div>
        </div>
      </div>
    ),
    { ...size, fonts },
  );
}
