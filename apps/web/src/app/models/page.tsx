import Link from "next/link";
import { ModalityTags, PageHeading, PageLinks } from "@/components/atlas-ui";
import { readModels } from "@/lib/atlas-server";
import { dateLabel, modalities, modelHref } from "@/lib/atlas-types";

export const metadata = {title: "Catálogo"};

type Search = Record<string, string | string[] | undefined>;

export default async function ModelsPage({searchParams}: {searchParams: Promise<Search>}) {
  const values = await searchParams;
  const query = new URLSearchParams();
  const one = (key: string) => typeof values[key] === "string" ? values[key] as string : "";
  const offset = Math.max(0, Math.min(10000, Number.parseInt(one("offset"), 10) || 0));
  const q = one("q").slice(0, 120);
  const modality = one("modality");
  const openness = one("openness");
  const year = one("year");
  const organization = one("organization").slice(0, 60);
  const order = one("order");
  if (q) query.set("q", q);
  if (Object.hasOwn(modalities, modality)) query.set("modality", modality);
  if (["public", "gated", "unavailable", "unknown"].includes(openness)) query.set("openness", openness);
  if (/^\d{4}$/.test(year) && Number(year) >= 2018 && Number(year) <= 2200) query.set("year", year);
  if (organization) query.set("organization", organization);
  if (["oldest", "recent", "name"].includes(order)) query.set("order", order);
  query.set("limit", "25");
  query.set("offset", String(offset));
  const catalog = await readModels(query);

  return <>
    <PageHeading title="Catálogo de modelos">Busca por nombre o filtra por modalidad, organización, año y acceso a pesos.</PageHeading>
    <form className="filters" action="/models">
      <label className="field">Buscar<input type="search" name="q" placeholder="GPT-1, FLUX, Sora…" defaultValue={q}/></label>
      <label className="field">Modalidad<select name="modality" defaultValue={modality}>
        <option value="">Todas</option>
        {Object.entries(modalities).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </select></label>
      <label className="field">Organización<input name="organization" placeholder="openai" defaultValue={organization}/></label>
      <label className="field">Año<input type="number" name="year" min={2018} max={2200} defaultValue={year}/></label>
      <label className="field">Pesos<select name="openness" defaultValue={openness}>
        <option value="">Todos</option><option value="public">Públicos</option><option value="gated">Restringidos</option><option value="unavailable">Sin acceso</option><option value="unknown">Sin verificar</option>
      </select></label>
      <label className="field">Orden<select name="order" defaultValue={order || "recent"}>
        <option value="recent">Más recientes</option><option value="oldest">Más antiguos</option><option value="name">Nombre</option>
      </select></label>
      <button className="button">Aplicar filtros</button>
    </form>
    <p className="meta">{catalog.total} {catalog.total === 1 ? "modelo encontrado" : "modelos encontrados"}{catalog.data_as_of ? " · Revisión " + catalog.data_as_of : ""}</p>
    {catalog.items.length ? <div className="model-grid">
      {catalog.items.map((model) => <Link href={modelHref(model.slug)} className="panel model-card" key={model.slug}>
        <div className="meta">{model.organization} · {dateLabel(model.event_date, model.date_precision)}</div>
        <h2>{model.name}</h2>
        <p>{model.summary ?? "Resumen pendiente de revisión."}</p>
        <p><ModalityTags values={model.outputs}/></p>
      </Link>)}
    </div> : <p className="panel">No hay modelos que coincidan con estos filtros.</p>}
    <PageLinks path="/models" query={query} offset={offset} hasMore={offset + 25 < catalog.total}/>
  </>;
}
