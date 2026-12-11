import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = {
  title: "DermaScanAI · Research Atlas",
  description: "Plateforme locale P2 de recherche et de preuves scientifiques",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fr">
      <body>{children}</body>
    </html>
  );
}
