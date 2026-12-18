"use client";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, FlaskConical } from "lucide-react";
import { api } from "@/lib/api";
import { useReference } from "./ReferenceGate";
export function useData<T>(path: string, enabled = true) {
  const reference = useReference();
  return useQuery<T>({
    queryKey: [path, reference],
    enabled,
    queryFn: ({ signal }) => api<T>(path, signal, undefined, reference),
    staleTime: 5000,
    gcTime: 30000,
    retry: 1,
  });
}
export const nf = (n: number | undefined) =>
  n !== undefined && Number.isFinite(n)
    ? new Intl.NumberFormat("fr-FR").format(n)
    : "—";
export function ErrorState({
  error,
  retry,
}: {
  error: Error;
  retry: () => void;
}) {
  return (
    <div role="alert" className="notice error">
      <AlertTriangle size={20} />
      <div>
        <strong>Données indisponibles</strong>
        <p>{error.message}</p>
        <button onClick={retry}>Réessayer</button>
      </div>
    </div>
  );
}
export function Empty({
  title,
  children,
}: {
  title: string;
  children?: React.ReactNode;
}) {
  return (
    <div className="empty">
      <FlaskConical size={36} />
      <h2 className="scientific-heading">{title}</h2>
      <p>{children || "Aucune donnée vérifiée disponible dans cet espace."}</p>
    </div>
  );
}

export function SpaceIntro({
  eyebrow,
  title,
  description,
  meta,
}: {
  eyebrow: string;
  title: string;
  description: string;
  meta?: string;
}) {
  return (
    <section className="space-intro" aria-label={title}>
      <div>
        <span className="eyebrow">{eyebrow}</span>
        <h2 className="scientific-heading">{title}</h2>
        <p>{description}</p>
      </div>
      {meta && <span className="space-intro-meta">{meta}</span>}
    </section>
  );
}
