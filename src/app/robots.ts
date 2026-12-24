import type { MetadataRoute } from "next";
import { SITE_URL } from "@/lib/locales";

/**
 * Crawlers may read every page. Personal pages (/s/<code>, /bloom and the
 * report) are kept out of search by their own noindex tags rather than here:
 * blocking them would stop crawlers seeing that tag, and would stop link
 * previews (some preview bots obey robots.txt) when a survey link is shared.
 */
export default function robots(): MetadataRoute.Robots {
  return {
    rules: { userAgent: "*", allow: "/", disallow: ["/api/", "/admin"] },
    sitemap: `${SITE_URL}/sitemap.xml`,
    host: SITE_URL,
  };
}
