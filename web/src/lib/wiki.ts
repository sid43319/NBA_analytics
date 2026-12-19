// Free-license player photos from Wikipedia / Wikimedia Commons.
// PageImages only returns freely licensed images by default (pilicense=free),
// and we fetch the Commons author + license so every photo is credited.
// Only the player's name is ever sent; results are cached for a day.

export type PlayerPhoto = {
  src: string;
  width: number;
  height: number;
  author: string;
  license: string;
  fileUrl: string;
};

const UA = "NBA-Analytics-Lab/2.0 (personal portfolio project)";
const ONE_DAY = 60 * 60 * 24;

function stripHtml(s: string): string {
  return s.replace(/<[^>]*>/g, "").replace(/\s+/g, " ").trim();
}

export async function getPlayerPhoto(name: string): Promise<PlayerPhoto | null> {
  try {
    const titles = [`${name} (basketball)`, name].join("|");
    const q = new URLSearchParams({
      action: "query",
      format: "json",
      formatversion: "2",
      redirects: "1",
      prop: "pageimages|description",
      piprop: "thumbnail|name",
      pithumbsize: "900",
      pilicense: "free",
      titles,
    });
    const res = await fetch(`https://en.wikipedia.org/w/api.php?${q}`, {
      headers: { "User-Agent": UA },
      next: { revalidate: ONE_DAY },
    });
    if (!res.ok) return null;
    const data = await res.json();
    const pages: Array<{
      description?: string;
      thumbnail?: { source: string; width: number; height: number };
      pageimage?: string;
      missing?: boolean;
    }> = data?.query?.pages ?? [];

    // Only accept an article that describes a basketball player, so a
    // namesake's photo never shows up.
    const page = pages.find(
      (p) => !p.missing && p.thumbnail && p.pageimage && /basketball/i.test(p.description ?? "")
    );
    if (!page?.thumbnail || !page.pageimage) return null;

    const meta = new URLSearchParams({
      action: "query",
      format: "json",
      formatversion: "2",
      prop: "imageinfo",
      iiprop: "extmetadata|url",
      titles: `File:${page.pageimage}`,
    });
    const metaRes = await fetch(`https://commons.wikimedia.org/w/api.php?${meta}`, {
      headers: { "User-Agent": UA },
      next: { revalidate: ONE_DAY },
    });
    if (!metaRes.ok) return null;
    const metaData = await metaRes.json();
    const info = metaData?.query?.pages?.[0]?.imageinfo?.[0];
    if (!info) return null; // not on Commons: skip rather than show uncredited
    const ext = info.extmetadata ?? {};

    return {
      src: page.thumbnail.source,
      width: page.thumbnail.width,
      height: page.thumbnail.height,
      author: stripHtml(ext.Artist?.value ?? "Unknown author"),
      license: stripHtml(ext.LicenseShortName?.value ?? "See file page"),
      fileUrl: info.descriptionurl ?? `https://commons.wikimedia.org/wiki/File:${page.pageimage}`,
    };
  } catch {
    return null;
  }
}
