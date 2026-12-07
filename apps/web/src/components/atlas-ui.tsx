import Link from "next/link";
import type { ReactNode } from "react";
import { modalities, type Modality } from "@/lib/atlas-types";

export function PageHeading({title, children}: {title: string; children?: ReactNode}) {
  return <header className="page-heading"><h1>{title}</h1>{children && <p>{children}</p>}</header>;
}

export function ModalityTags({values}: {values: Modality[]}) {
  return <span className="tag-list">{values.map((value) =>
    <span key={value} className={"tag-" + value}>{modalities[value]}</span>
  )}</span>;
}

export function PageLinks({path, query, offset, hasMore}: {
  path: string; query: URLSearchParams; offset: number; hasMore: boolean;
}) {
  function href(next: number) {
    const search = new URLSearchParams(query);
    search.set("offset", String(next));
    return path + "?" + search;
  }
  if (!offset && !hasMore) return null;
  return <nav className="pagination" aria-label="Paginación">
    {offset > 0 && <Link className="button secondary" href={href(Math.max(0, offset - 25))}>Anterior</Link>}
    {hasMore && <Link className="button secondary" href={href(offset + 25)}>Siguiente</Link>}
  </nav>;
}

export function SourceLink({url, children}: {url: string; children: ReactNode}) {
  let target: URL;
  try {
    target = new URL(url);
  } catch {
    return <span>{children}</span>;
  }
  return target.protocol === "https:" ? <a href={target.href}>{children}</a> : <span>{children}</span>;
}
