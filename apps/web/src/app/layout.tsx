import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

import "./globals.css";

export const metadata: Metadata = {
  title: {default: "AI Atlas", template: "%s | AI Atlas"},
  description: "Catálogo de modelos de IA con fuentes verificables.",
};

const navigation = [
  ["/models", "Catálogo"], ["/timeline", "Cronología"], ["/compare", "Comparar"], ["/chat", "Chat"],
] as const;

export default function RootLayout({children}: {children: ReactNode}) {
  return <html lang="es">
    <body>
      <a className="skip" href="#contenido">Saltar al contenido</a>
      <header className="site-header">
        <div className="header-inner">
          <Link href="/" className="brand"><span aria-hidden="true">✳</span> AI Atlas</Link>
          <nav aria-label="Navegación principal">{navigation.map(([href, label]) =>
            <Link key={href} href={href}>{label}</Link>)}</nav>
        </div>
      </header>
      <main id="contenido" className="main">{children}</main>
    </body>
  </html>;
}
