"use client";

import { useState, type FormEvent } from "react";
import { ModalityTags, SourceLink } from "@/components/atlas-ui";
import { postAtlas } from "@/lib/atlas-client";
import { dateLabel, type Comparison } from "@/lib/atlas-types";

export function CompareForm({options}: {options: {slug: string; name: string; organization: string}[]}) {
  const [selection, setSelection] = useState(["", "", "", ""]);
  const [result, setResult] = useState<Comparison | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const count = selection.filter(Boolean).length;

  async function compare(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setResult(null);
    const date = new FormData(event.currentTarget).get("as_of");
    try {
      setResult(await postAtlas<Comparison>("compare", {
        models: selection.filter(Boolean),
        metrics: ["release_date", "license", "modalities", "prices", "benchmarks"],
        as_of: date || null,
      }));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "No se pudo realizar la comparación.");
    } finally {
      setBusy(false);
    }
  }

  return <div className="content-stack">
    <form className="filters panel" onSubmit={compare} aria-busy={busy}>
      {selection.map((value, index) =>
        <label className="field" key={index}>Modelo {index + 1}
          <select value={value} onChange={(event) => {
            const next = event.target.value;
            setSelection((previous) => previous.map((slug, position) => position === index ? next : slug));
          }}>
            <option value="">Seleccionar</option>
            {options.map((option) => <option key={option.slug} value={option.slug}
              disabled={value !== option.slug && selection.includes(option.slug)}>{option.name} · {option.organization}</option>)}
          </select>
        </label>
      )}
      <label className="field">Fecha de corte<input name="as_of" type="date"/></label>
      <button className="button" disabled={count < 2 || busy}>{busy ? "Comparando…" : "Comparar"}</button>
    </form>
    {error && <p className="error" role="alert">{error}</p>}
    {result && <section className="panel content-stack" aria-label="Resultados de comparación">
      <h2>Resultados</h2>
      <div className="table-wrap"><table>
        <thead><tr><th>Modelo</th><th>Primer evento documentado</th><th>Licencia</th><th>Modalidad</th></tr></thead>
        <tbody>{result.models.map((model) => <tr key={model.slug}>
          <th scope="row">{model.name}</th>
          <td>{model.release_date ? <SourceLink url={model.release_date.source_url}>{dateLabel(model.release_date.event_date, model.release_date.date_precision)}</SourceLink> : "Sin dato"}</td>
          <td>{model.license ? <SourceLink url={model.license.source_url}>{model.license.value}</SourceLink> : "Sin dato"}</td>
          <td>{model.modalities ? <ModalityTags values={model.modalities}/> : "Sin dato"}</td>
        </tr>)}</tbody>
      </table></div>
      <h2>Precios y benchmarks</h2>
      {result.observations.length ? result.observations.map((group, index) =>
        <div key={index} className="panel">
          <h3>{group.metric} · {group.evaluator} · {group.unit}{group.currency ? " · " + group.currency : ""}</h3>
          {group.version && <p>Versión {group.version}</p>}
          {!group.comparable && <p>Sin otra observación compatible en la selección.</p>}
          <ul>{group.items.map((item) => <li key={item.slug + (item.offer ?? "")}>
            <SourceLink url={item.source_url}>{result.models.find((model) => model.slug === item.slug)?.name ?? item.slug}: {item.value}</SourceLink>
          </li>)}</ul>
        </div>
      ) : <p>Sin observaciones verificadas para esta selección.</p>}
    </section>}
  </div>;
}
