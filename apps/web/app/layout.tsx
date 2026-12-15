import type { Metadata } from "next";
import type { ReactNode } from "react";
import "@techlit/ui/styles.css";
import "./globals.css";
import "./studio.css";

export const metadata: Metadata = {
  title: "TechLIT AI Movie Studio",
  description: "Production-grade AI filmmaking control plane"
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body className="techlit-ui">{children}</body>
    </html>
  );
}
