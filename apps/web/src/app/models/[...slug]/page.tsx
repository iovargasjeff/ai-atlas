import Link from "next/link";
import { notFound } from "next/navigation";
import { ModalityTags, PageHeading, SourceLink } from "@/components/atlas-ui";
import { AtlasError, readModel } from "@/lib/atlas-server";
import { dateLabel, eventLabels, modelHref } from "@/lib/atlas-types";

export default async function ModelDetail({params}: {params: Promise<{slug: string[]}>}) {
  const {slug} = await params;
  if (slug.length !== 2) notFound();
  const model = await readModel(slug).catch((error) => {
    if (error instanceof AtlasError && error.status === 404) notFound();
    throw error;
  });
  const evidence = new Map<string, string>();
  for (const row of [...model.events, ...model.facts]) evidence.set(row.source_id, row.source_url);
  return <>
    <PageHeading title={model.name}>{model.organization} · {model.family}</PageHeading>
    <div className="content-stack">
      <section className="panel">
        <h2>Ficha</h2>
        <p>{model.summary ?? "Resumen pendiente de revisión."}</p>
        <p><ModalityTags values={model.outputs}/></p>
        <p>Licencia: {model.license_id ?? "Sin evidencia verificada"}</p>
      </section>
      <section className="panel">
        <h2>Eventos</h2>
        {model.events.length ? <ul>{model.events.map((event, index) =>
          <li key={event.source_id + index}>
            <SourceLink url={event.source_url}>{dateLabel(event.event_date, event.date_precision)} · {eventLabels[event.event_type] ?? event.event_type}</SourceLink>
          </li>)}</ul> : <p>Sin eventos registrados.</p>}
      </section>
      {model.variants.length > 0 && <section className="panel">
        <h2>Familia y variantes</h2>
        <ul>{model.variants.map((variant) => <li key={variant.slug}>
          <Link href={modelHref(variant.slug)}>{variant.name}</Link>
        </li>)}</ul>
      </section>}
      <section className="panel">
        <h2>Fuentes</h2>
        <ul className="source-list">{[...evidence].map(([id, url]) =>
          <li key={id}><SourceLink url={url}>{new URL(url).hostname} · {id}</SourceLink></li>
        )}</ul>
      </section>
    </div>
  </>;
}
