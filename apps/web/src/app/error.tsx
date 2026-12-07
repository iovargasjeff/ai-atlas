"use client";

export default function ErrorPage({reset}: {reset: () => void}) {
  return <div className="panel content-stack" role="alert">
    <h1>No se pudo cargar esta página</h1>
    <p>El servicio de AI Atlas no está disponible en este momento.</p>
    <button className="button secondary" type="button" onClick={reset}>Reintentar</button>
  </div>;
}
