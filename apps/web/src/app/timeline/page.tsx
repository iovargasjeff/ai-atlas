import Link from "next/link";
import { PageHeading, PageLinks, SourceLink } from "@/components/atlas-ui";
import { readTimeline } from "@/lib/atlas-server";
import { dateLabel, eventLabels, modalities, modelHref } from "@/lib/atlas-types";

export const metadata = {title: "Cronología"};

export default async function TimelinePage({searchParams}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const values = await searchParams;
  const query = new URLSearchParams({limit: "25"});
  const modality = typeof values.modality === "string" ? values.modality : "";
  const asOf = typeof values.as_of === "string" ? values.as_of : "";
  const offset = typeof values.offset === "string"
    ? Math.max(0, Math.min(10000, Number.parseInt(values.offset, 10) || 0)) : 0;
  query.set("offset", String(offset));
  if (Object.hasOwn(modalities, modality)) query.set("modality", modality);
  if (/^\d{4}-\d{2}-\d{2}$/.test(asOf) && !Number.isNaN(Date.parse(asOf))) query.set("as_of", asOf);
  const timeline = await readTimeline(query);
  return <>
    <PageHeading title="Cronología">Eventos documentados desde 2018.</PageHeading>
    <form className="filters" action="/timeline">
      <label className="field">Modalidad<select name="modality" defaultValue={modality}>
        <option value="">Todas</option>
        {Object.entries(modalities).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </select></label>
      <label className="field">Hasta<input type="date" name="as_of" defaultValue={asOf}/></label>
      <button className="button">Aplicar filtros</button>
    </form>
    <ol className="content-stack" aria-label="Eventos">
      {timeline.items.map((event, index) => <li className="panel record" key={event.slug + event.source_id + index}>
        <time dateTime={dateLabel(event.event_date, event.date_precision)}>{dateLabel(event.event_date, event.date_precision)}</time>
        <div><h2><Link href={modelHref(event.slug)}>{event.name}</Link></h2>
          <p>{eventLabels[event.event_type] ?? event.event_type} · <SourceLink url={event.source_url}>Fuente</SourceLink></p>
        </div>
      </li>)}
    </ol>
    {timeline.items.length === 0 && <p className="panel">No hay eventos en ese rango.</p>}
    <PageLinks path="/timeline" query={query} offset={offset} hasMore={timeline.has_more}/>
  </>;
}
