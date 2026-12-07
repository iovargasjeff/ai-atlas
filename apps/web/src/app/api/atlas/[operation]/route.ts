import { atlasURL } from "@/lib/atlas-server";

const operations = new Set(["chat", "compare"]);
const LIMIT = 16_384;

export async function POST(request: Request, context: {params: Promise<{operation: string}>}) {
  const {operation} = await context.params;
  if (!operations.has(operation)) return Response.json({message: "Operación desconocida."}, {status: 404});
  if (!request.headers.get("content-type")?.startsWith("application/json")) {
    return Response.json({message: "Se requiere JSON."}, {status: 415});
  }
  const reader = request.body?.getReader();
  if (!reader) return Response.json({message: "Solicitud vacía."}, {status: 400});
  const decoder = new TextDecoder();
  let size = 0;
  let body = "";
  try {
    while (true) {
      const {done, value} = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > LIMIT) {
        await reader.cancel();
        return Response.json({message: "Solicitud demasiado grande."}, {status: 413});
      }
      body += decoder.decode(value, {stream: true});
    }
    body += decoder.decode();
  } catch {
    return Response.json({message: "Solicitud inválida."}, {status: 400});
  }
  try {
    const headers = new Headers({"content-type": "application/json"});
    const token = process.env.ATLAS_SERVICE_TOKEN;
    if (token) headers.set("x-atlas-service-token", token);
    const response = await fetch(atlasURL("/v1/" + operation), {
      method: "POST", headers, body, cache: "no-store",
      redirect: "error", signal: AbortSignal.timeout(28_000),
    });
    const type = response.headers.get("content-type");
    if (!type?.includes("application/json")) {
      return Response.json({message: "La API devolvió una respuesta inesperada."}, {status: 502});
    }
    const forwarded = new Headers({"content-type": "application/json"});
    const retryAfter = response.headers.get("retry-after");
    if (retryAfter) forwarded.set("retry-after", retryAfter);
    return new Response(response.body, {status: response.status, headers: forwarded});
  } catch {
    return Response.json({message: "La API de AI Atlas no está disponible."}, {status: 503});
  }
}
