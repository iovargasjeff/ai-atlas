import type { EventItem, ModelProfile, PageResult } from "./atlas-types";

export class AtlasError extends Error {
  constructor(public readonly status: number) {
    super("El servicio de AI Atlas no está disponible.");
  }
}

export function atlasURL(path: string) {
  const base = process.env.ATLAS_API_URL || "http://127.0.0.1:7860";
  return new URL(path, base);
}

async function read<T>(path: string): Promise<T> {
  try {
    const response = await fetch(atlasURL(path), {cache: "no-store", signal: AbortSignal.timeout(8000)});
    if (!response.ok) throw new AtlasError(response.status);
    return await response.json() as T;
  } catch (error) {
    if (error instanceof AtlasError) throw error;
    throw new AtlasError(503);
  }
}

export function readModels(params: URLSearchParams = new URLSearchParams()) {
  return read<PageResult>("/v1/models?" + params);
}

export function readModel(parts: string[]) {
  return read<ModelProfile>("/v1/models/" + parts.map(encodeURIComponent).join("/"));
}

export function readTimeline(params: URLSearchParams) {
  return read<{items: EventItem[]; has_more: boolean}>("/v1/timeline?" + params);
}
