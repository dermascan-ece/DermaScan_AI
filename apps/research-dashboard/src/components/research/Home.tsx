"use client";
import { useState } from "react";
import dynamic from "next/dynamic";
import { api, type Overview, type Graph } from "@/lib/api";
import { nf } from "./shared";
import {
  Atom,
  ArrowUpRight,
  ShieldCheck,
  Database,
  ScanLine,
  AlertTriangle,
  ChevronRight,
} from "lucide-react";
import { safeRatio } from "@/lib/visual-state";
const Scene = dynamic(() => import("@/components/Scene"), {
  ssr: false,
  loading: () => <p role="status">Chargement du moteur 3D…</p>,
});
const SkinScene = dynamic(() => import("@/components/SkinScene"), {
  ssr: false,
  loading: () => <p role="status">Chargement de la coupe pédagogique…</p>,
});
export default function Home({
  summary: s,
  go,
}: {
  summary: Overview;
  go: (n: number) => void;
}) {
  // The atlas is the primary reading of the command center. It remains
  // optional at runtime through the 2D/fallback path exposed by Scene.
  const [sources3d, setSources3d] = useState(true);
  const [skinLayer, setSkinLayer] = useState("dermis");
  const sourceGraph: Graph = {
    nodes: Object.keys(s.datasets).map((id) => ({ id, dataset: id })),
    edges: Object.keys(s.datasets)
      .slice(1)
      .map((_, i) => [0, i + 1] as [number, number]),
    synthetic: s.synthetic,
    layout_semantics: "Illustration des sources, pas une distance scientifique",
  };
  return (
    <>
      <button
        className="button secondary"
        aria-pressed={sources3d}
        onClick={() => setSources3d(!sources3d)}
      >
        {sources3d ? "Masquer l’atlas 3D" : "Afficher l’atlas 3D"}
      </button>
      {sources3d && (
        <section className="panel atlas-scene">
          <div className="panel-top">
            <div>
              <p className="eyebrow">CATALOGUE UNIFIÉ · VUE SPATIALE</p>
              <h2 className="scientific-heading">L’écosystème des sources actives</h2>
            </div>
            <span className="muted">Illustration — pas une distance scientifique</span>
          </div>
          <Scene graph={sourceGraph} onSelect={() => {}} />
          <p className="legend">
            Schéma illustratif des sources. Rotation et zoom possibles ; aucun
            lien clinique ni distance mesurée.
          </p>
        </section>
      )}
      <section className="panel skin-lab">
        <div className="panel-top">
          <div>
            <p className="eyebrow">VISUALISATION PÉDAGOGIQUE · WEBGL</p>
            <h2 className="scientific-heading">Coupe de peau interactive</h2>
          </div>
          <span className="muted">Illustration générique — aucune profondeur anatomique mesurée</span>
        </div>
        <div className="skin-lab-grid">
          <SkinScene active={skinLayer} />
          <div className="skin-lab-copy">
            <p>
              Une scène 3D légère pour expliquer les niveaux de la peau avant
              d'examiner les données. Elle ne représente pas un patient et ne
              produit aucun résultat clinique.
            </p>
            <div className="layer-switch" role="group" aria-label="Couche pédagogique sélectionnée">
              {[
                ["epidermis", "Épiderme"],
                ["dermis", "Derme"],
                ["hypoderme", "Hypoderme"],
              ].map(([id, label]) => (
                <button
                  key={id}
                  className={skinLayer === id ? "active" : ""}
                  aria-pressed={skinLayer === id}
                  onClick={() => setSkinLayer(id)}
                >
                  {label}
                </button>
              ))}
            </div>
            <dl className="skin-facts">
              <div><dt>Interaction</dt><dd>rotation · zoom · sélection</dd></div>
              <div><dt>Statut</dt><dd>pédagogique et hors diagnostic</dd></div>
              <div><dt>Fallback</dt><dd>vue texte si GPU indisponible</dd></div>
            </dl>
          </div>
        </div>
      </section>
      <section className="stats-strip" aria-label="Effectifs observés">
        {[
          ["Sources", s.dataset_count],
          ["Photos lisibles", s.readable_photographs],
          ["Fichiers uniques", s.unique_readable_sha256],
          ["Masques", s.masks?.masks],
        ].map(([label, value]) => (
          <div key={label}>
            <span>{label}</span>
            <strong>{nf(Number(value))}</strong>
            <small>artefacts locaux vérifiés</small>
          </div>
        ))}
      </section>
      <div className="section-title">
        <h2>La preuve, en cours de construction</h2>
        <span className="muted">Aucun score officiel disponible</span>
      </div>
      <div className="evidence-grid">
        <section className="panel source-panel">
          <div className="panel-top">
            <h3>Constellation des sources</h3>
            <Database size={18} />
          </div>
          {Object.entries(s.datasets).map(([name, d]) => (
            <div className="source-row" key={name}>
              <span className="source-icon">
                {name.startsWith("ham")
                  ? "H"
                  : name.startsWith("pad")
                    ? "P"
                    : "I"}
              </span>
              <div>
                <strong>{name.replaceAll("_", " ").toUpperCase()}</strong>
                <small>{d.license.join(" · ")}</small>
              </div>
              <span>
                {nf(d.photographs)}
                <small>photographies</small>
              </span>
            </div>
          ))}
          <button className="text-link" onClick={() => go(1)}>
            Comparer les sources <ArrowUpRight size={15} />
          </button>
        </section>
        <section className="panel">
          <div className="panel-top">
            <h3>Validation humaine</h3>
            <ScanLine size={18} />
          </div>
          <div className="review-number">
            {nf(s.review.records)}
            <small>décisions historisées</small>
          </div>
          <div className="progress-track">
            <div
              style={{
                width: `${100 * safeRatio(s.review.agreed, s.review.pairs)}%`,
              }}
            />
          </div>
          <p className="muted">
            {nf(s.review.pairs)} paires disponibles · {s.review.groups ?? "—"}{" "}
            groupes historiques.
            <br />
            Les groupes ne confirment pas une identité clinique.
          </p>
          <button className="button secondary" onClick={() => go(3)}>
            Ouvrir la revue <ChevronRight size={15} />
          </button>
        </section>
        <section className="panel attention">
          <span className="eyebrow">POINT DE CONTRÔLE</span>
          <h3>
            Le test reste
            <br />
            un candidat.
          </h3>
          <p>
            Les approbations P2-A, P2-B et P3 sont nécessaires avant le gel et
            l’évaluation officielle.
          </p>
          <div className="status-line">
            <span className="amber-dot" /> Validation en attente
          </div>
          <button className="text-link" onClick={() => go(6)}>
            Voir les dépendances <ArrowUpRight size={15} />
          </button>
        </section>
      </div>
      <div className="bottom-evidence">
        <div>
          <ShieldCheck />
          <strong>
            {s.integrity.status === "verified_historical"
              ? "Intégrité historique vérifiée"
              : "Preuve d’intégrité indisponible"}
          </strong>
          <span>
            {s.integrity.status === "verified_historical"
              ? "Le dernier scan complet est conservé comme preuve, sans annoncer un nouveau calcul."
              : "Aucun scan complet vérifiable dans cette racine de données. Le contrôle rapide reste distinct d’un scan des photos."}
          </span>
        </div>
        <div>
          <AlertTriangle />
          <strong>{nf(s.quarantined_photographs)} photos en quarantaine</strong>
          <span>
            Consultation individuelle bloquée · DDI en attente · DVC suspendu
          </span>
        </div>
      </div>
    </>
  );
}

export function HomeHero({ go }: { go: (n: number) => void }) {
  return (
    <section className="command-hero">
      <div className="hero-copy">
        <span className="tag">
          RESEARCH ATLAS <span>● LIVE LOCAL</span>
        </span>
        <h2>
          De la donnée
          <br />à la <em>preuve.</em>
        </h2>
        <p>
          Un espace pour explorer les données dermatologiques, examiner les
          similarités et préparer une évaluation reproductible.
        </p>
        <button className="button primary" onClick={() => go(2)}>
          Explorer les relations <ArrowUpRight size={17} />
        </button>
      </div>
      <div
        className="orbit-art"
        aria-label="Schéma illustratif des trois sources de données"
      >
        <div className="orbit o1" />
        <div className="orbit o2" />
        <div className="orbit o3" />
        <div className="core">
          <Atom size={38} />
          <small>
            UNIFIED
            <br />
            DATASET
          </small>
        </div>
        <div className="satellite sat1">
          HAM<span>dermoscopie</span>
        </div>
        <div className="satellite sat2">
          ISIC<span>archive</span>
        </div>
        <div className="satellite sat3">
          PAD<span>quarantaine</span>
        </div>
        <span className="orbit-caption">
          RELATIONS DE SOURCES · ILLUSTRATION
        </span>
      </div>
    </section>
  );
}
