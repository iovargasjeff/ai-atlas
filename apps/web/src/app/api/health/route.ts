import { atlasURL, readModels } from "@/lib/atlas-server";

export const dynamic = "force-dynamic";

export async function GET() {
  const release = process.env.ATLAS_RELEASE || "local";
  const headers = {"Cache-Control": "no-store"};
  try {
    const upstream = await fetch(atlasURL("/health/ready"), {
      cache: "no-store",
      signal: AbortSignal.timeout(4000),
    });
    if (!upstream.ok) throw new Error("API unavailable");
    const catalog = await readModels(new URLSearchParams({limit: "1"}));
    if (catalog.total < 1) throw new Error("Catalog empty");
    return Response.json({status: "ok", release, models: catalog.total}, {headers});
  } catch {
    return Response.json({status: "unavailable", release}, {status: 503, headers});
  }
}
