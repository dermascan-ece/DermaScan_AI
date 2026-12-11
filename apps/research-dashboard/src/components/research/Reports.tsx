"use client";

import dynamic from "next/dynamic";
import { api } from "@/lib/api";
import { useData, ErrorState } from "./shared";
import { Download, FileText } from "lucide-react";
export default function Reports() {
  const q = useData<{
    items: { id: string; title: string; available: boolean }[];
  }>("reports");
  return (
    <section className="panel">
      <h2>Documents de référence</h2>
      <p className="muted">
        Liste blanche de documents. Aucun accès arbitraire aux fichiers locaux.
      </p>
      {q.isError ? (
        <ErrorState error={q.error} retry={() => q.refetch()} />
      ) : (
        q.data?.items.map((r) => (
          <div className="report-row" key={r.id}>
            <FileText />
            <div>
              <h3>{r.title}</h3>
              <span>Markdown · preuve et procédure</span>
            </div>
            {r.available ? (
              <a
                className="button secondary"
                href={"/api/v1/reports/" + r.id}
                download
              >
                Télécharger <Download size={15} />
              </a>
            ) : (
              <span>Indisponible</span>
            )}
          </div>
        ))
      )}
    </section>
  );
}
