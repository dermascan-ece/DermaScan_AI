"use client";
import {
  createContext,
  useContext,
  useEffect,
  useRef,
  type ReactNode,
} from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, type Mode } from "@/lib/api";

type Reference = {
  token: string;
  status: string;
  approved: boolean;
  catalogue_version?: string;
};
export const ReferenceContext = createContext<string | undefined>(undefined);
export const useReference = () => useContext(ReferenceContext);
export function referenceUrl(path: string, token?: string) {
  return token
    ? path +
        (path.includes("?") ? "&" : "?") +
        "reference=" +
        encodeURIComponent(token)
    : path;
}
export default function ReferenceGate({
  mode,
  children,
}: {
  mode: Mode;
  children: ReactNode;
}) {
  const q = useQuery<Reference>({
    queryKey: ["scientific-reference"],
    queryFn: ({ signal }) => api("references", signal),
    enabled: mode === "real",
    refetchInterval: 2000,
    retry: 1,
    staleTime: 0,
  });
  const client = useQueryClient(),
    previous = useRef<string | undefined>(undefined);
  useEffect(() => {
    const old = previous.current,
      next = mode === "synthetic" ? "synthetic-geometric-v1" : q.data?.token;
    if (old && old !== next) {
      const predicate = (query: { queryKey: readonly unknown[] }) =>
        query.queryKey[1] === old;
      void client.cancelQueries({ predicate });
      client.removeQueries({ predicate });
    }
    previous.current = next;
  }, [q.data?.token, mode, client]);
  if (mode === "synthetic")
    return (
      <ReferenceContext.Provider value="synthetic-geometric-v1">
        <div key="synthetic">{children}</div>
      </ReferenceContext.Provider>
    );
  if (q.isPending)
    return <p role="status">Validation des références scientifiques…</p>;
  if (
    q.isError ||
    !q.data ||
    !["candidate", "approved"].includes(q.data.status)
  )
    return (
      <div role="alert" className="notice error">
        Références scientifiques absentes ou invalides. Affichage individuel
        bloqué.
        <button onClick={() => q.refetch()}>Revérifier les références</button>
      </div>
    );
  return (
    <ReferenceContext.Provider value={q.data.token}>
      <div key={q.data.token} data-reference={q.data.token}>
        <p className="reference-status">
          {q.data.approved
            ? "Référence approuvée"
            : "Découpage candidat · approbations en attente"}{" "}
          · {q.data.catalogue_version}
        </p>
        {children}
      </div>
    </ReferenceContext.Provider>
  );
}
