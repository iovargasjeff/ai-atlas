import Link from "next/link";

export default function HomePage() {
  return <>
    <section className="hero">
      <div>
        <h1>AI Atlas</h1>
        <p>Explora la historia de los modelos de IA de texto, imagen y video, con fuentes para comprobar cada ficha.</p>
        <div className="actions">
          <Link href="/models" className="button">Explorar catálogo</Link>
          <Link href="/chat" className="button secondary">Consultar fuentes</Link>
        </div>
      </div>
      <div className="atlas-mark" aria-hidden="true">✳</div>
    </section>
    <div className="feature-grid">
      <Link href="/models?modality=text" className="panel feature"><h2>Texto</h2><p>Modelos de lenguaje y razonamiento.</p></Link>
      <Link href="/models?modality=image" className="panel feature"><h2>Imagen</h2><p>Generación y edición visual.</p></Link>
      <Link href="/models?modality=video" className="panel feature"><h2>Video</h2><p>Modelos de video desde texto o imagen.</p></Link>
    </div>
  </>;
}
