"use client";

import { Fragment, useState, type FormEvent } from "react";
import { SourceLink } from "@/components/atlas-ui";
import { postAtlas } from "@/lib/atlas-client";
import { modalities, type ChatResult } from "@/lib/atlas-types";

const examples = [
  "¿Cuándo se presentó GPT-1?",
  "¿Qué licencia tiene FLUX.1 [schnell]?",
  "¿Cuándo se lanzó Sora Turbo?",
];

export function ChatForm() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<ChatResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function ask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const modality = fields.get("modality");
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(await postAtlas<ChatResult>("chat", {
        question: question.trim(), language: "es",
        filters: {modalities: modality ? [modality] : []},
      }));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "No se pudo completar la consulta.");
    } finally {
      setBusy(false);
    }
  }

  return <div className="content-stack">
    <form className="panel content-stack" onSubmit={ask} aria-busy={busy}>
      <label className="field">Pregunta<textarea required maxLength={2000} value={question}
        onChange={(event) => setQuestion(event.target.value)} placeholder={examples[0]}/></label>
      <label className="field">Modalidad<select name="modality">
        <option value="">Todas</option>
        {Object.entries(modalities).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </select></label>
      <div className="option-list" aria-label="Preguntas sugeridas">
        {examples.map((example) => <button type="button" className="button secondary" key={example}
          onClick={() => setQuestion(example)}>{example}</button>)}
      </div>
      <button className="button" disabled={busy || !question.trim()}>{busy ? "Buscando evidencia…" : "Consultar"}</button>
    </form>
    <div aria-live="polite" className="content-stack">
      {error && <p role="alert" className="error">{error}</p>}
      {result && <section className="panel content-stack" aria-label="Respuesta">
        <h2>{result.status === "insufficient_evidence" ? "Sin evidencia suficiente"
          : result.status === "partial" ? "Respuesta parcial" : "Respuesta"}</h2>
        <p className="chat-answer">{result.answer.split(/(\[S\d+\])/g).map((part, index) => {
          const citation = result.citations.find(({id}) => "[" + id + "]" === part);
          return citation
            ? <SourceLink key={index} url={citation.url}>{part}</SourceLink>
            : <Fragment key={index}>{part}</Fragment>;
        })}</p>
        {result.citations.length > 0 && <ol className="source-list">
          {result.citations.map((citation) => <li key={citation.id}>
            <SourceLink url={citation.url}>{citation.title}</SourceLink> · {citation.locator}
          </li>)}
        </ol>}
        {result.provider_notice && <p className="meta">Gemini no está disponible temporalmente. La respuesta usa las fuentes del catálogo.</p>}
        <p className="meta">{result.mode === "extractive" ? "Evidencia del catálogo" : "Selección asistida por Gemini"}{result.data_as_of ? " · Revisión " + result.data_as_of : ""}</p>
      </section>}
    </div>
  </div>;
}
