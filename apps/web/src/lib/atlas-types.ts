export type Modality = "text" | "image" | "video";

export type ModelItem = {
  slug: string;
  name: string;
  version: string;
  variant: string | null;
  organization: string;
  organization_slug: string;
  family: string;
  outputs: Modality[];
  summary: string | null;
  license_id: string | null;
  weights_access: string;
  event_date: string | null;
  date_precision: "day" | "month" | "year" | null;
  event_type: string | null;
};

export type EventItem = {
  slug: string;
  name: string;
  event_date: string;
  date_precision: "day" | "month" | "year";
  event_type: string;
  source_id: string;
  source_url: string;
};

export type PageResult = {
  items: ModelItem[];
  total: number;
  limit: number;
  offset: number;
  data_as_of: string | null;
};

export type ModelProfile = ModelItem & {
  facts: {field: string; value: unknown; source_id: string; source_url: string}[];
  events: EventItem[];
  variants: Pick<ModelItem, "slug" | "name" | "version" | "variant">[];
};

export type ChatResult = {
  answer: string;
  mode: "extractive" | "gemini";
  provider_notice?: "provider_unavailable" | null;
  status: "answered" | "partial" | "insufficient_evidence";
  citations: {id: string; title: string; url: string; locator: string}[];
  data_as_of: string | null;
};

export type Comparison = {
  models: {slug: string; name: string; release_date: EventItem | null;
    license: {value: string; source_url: string} | null; modalities: Modality[] | null}[];
  observations: {kind: string; metric: string; evaluator: string; version: string | null;
    currency: string | null; unit: string; comparable: boolean;
    items: {slug: string; value: string; offer: string | null; source_url: string}[]}[];
};

export const modalities = {text: "Texto", image: "Imagen", video: "Video"} as const;
export const eventLabels: Record<string, string> = {
  announced: "Anuncio", published: "Publicación", released: "Lanzamiento",
  hub_registered: "Registro del repositorio",
};

export function dateLabel(date: string | null, precision: ModelItem["date_precision"] = "day") {
  if (!date) return "Sin fecha verificada";
  if (precision === "year") return date.slice(0, 4);
  if (precision === "month") return date.slice(0, 7);
  return date;
}

export function modelHref(slug: string) {
  return "/models/" + slug.split("/").map(encodeURIComponent).join("/");
}
