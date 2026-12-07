import type { Metadata } from "next";
import type { ReactNode } from "react";

import "./globals.css";

export const metadata: Metadata = {
  title: "AI Atlas",
  description: "Catálogo documental de modelos de inteligencia artificial.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="es">
      <body className="min-h-screen bg-neutral-50 text-neutral-950 antialiased">
        {children}
      </body>
    </html>
  );
}
