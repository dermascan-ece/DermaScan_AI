"use client";
import { useState, useEffect } from "react";
import dynamic from "next/dynamic";
import {
  QueryClient,
  QueryClientProvider,
  useQueryClient,
} from "@tanstack/react-query";

import {
  Atom,
  ArrowUpRight,
  Command,
  Search,
  Sun,
  Moon,
  PanelLeft,
  ChevronRight,
  RefreshCw,
  ShieldCheck,
  Database,
  Network,
  ScanLine,
  FlaskConical,
  Workflow,
  FileText,
  Layers,
} from "lucide-react";
import { api, type Mode, type Overview } from "@/lib/api";
import { useData, ErrorState } from "@/components/research/shared";
import Home, { HomeHero } from "@/components/research/Home";
import ReferenceGate from "@/components/research/ReferenceGate";
import { PAGE_PATHS } from "@/lib/navigation";
const DatasetView = dynamic(() => import("@/components/research/DatasetView"), {
  ssr: false,
  loading: () => <p role="status">Chargement…</p>,
});
const Universe = dynamic(() => import("@/components/research/Universe"), {
  ssr: false,
  loading: () => <p role="status">Chargement…</p>,
});
const Review = dynamic(() => import("@/components/research/Review"), {
  ssr: false,
  loading: () => <p role="status">Chargement…</p>,
});
const Masks = dynamic(() => import("@/components/research/Masks"), {
  ssr: false,
  loading: () => <p role="status">Chargement…</p>,
});
const Evaluation = dynamic(() => import("@/components/research/Evaluation"), {
  ssr: false,
  loading: () => <p role="status">Chargement…</p>,
});
const PipelineView = dynamic(
  () => import("@/components/research/PipelineView"),
  { ssr: false, loading: () => <p role="status">Chargement…</p> },
);
const Reports = dynamic(() => import("@/components/research/Reports"), {
  ssr: false,
  loading: () => <p role="status">Chargement…</p>,
});
const pages = [
  ["Command Center", Atom],
  ["Dataset Intelligence", Database],
  ["Similarity Universe", Network],
  ["Revue collaborative", ScanLine],
  ["Mask Laboratory", Layers],
  ["Evaluation Studio", FlaskConical],
  ["Pipeline Explorer", Workflow],
  ["Rapports & preuves", FileText],
] as const;
function App({ initialPage }: { initialPage: number }) {
  const [page, setPage] = useState(initialPage),
    [mode, setMode] = useState<Mode>("real"),
    [light, setLight] = useState(false),
    [palette, setPalette] = useState(false),
    [search, setSearch] = useState(""),
    [menu, setMenu] = useState(false),
    [small, setSmall] = useState(false);
  const [modeReady, setModeReady] = useState(false);
  const [animated, setAnimated] = useState(true);
  const overview = useData<Overview>("overview?mode=" + mode, modeReady);
  const client = useQueryClient();
  const [presenting, setPresenting] = useState(false),
    [presentationMessage, setPresentationMessage] = useState("");
  useEffect(() => {
    if (new URLSearchParams(location.search).get("mode") === "synthetic")
      setMode("synthetic");
    setModeReady(true);
    const back = () => {
      const found = PAGE_PATHS.indexOf(location.pathname);
      setPage(found < 0 ? 0 : found);
      setMode(
        presenting ||
          new URLSearchParams(location.search).get("mode") === "synthetic"
          ? "synthetic"
          : "real",
      );
    };
    window.addEventListener("popstate", back);
    return () => window.removeEventListener("popstate", back);
  }, [presenting]);
  async function presentation() {
    setPresenting(true);
    setMode("synthetic");
    setPage(0);
    setAnimated(false);
    history.pushState({ page: 0 }, "", PAGE_PATHS[0] + "?mode=synthetic");
    try {
      await document.documentElement.requestFullscreen();
    } catch {
      setPresentationMessage(
        "Plein écran indisponible : la visite reste accessible dans cette fenêtre.",
      );
    }
  }
  useEffect(() => {
    setLight(localStorage.getItem("p2-theme") === "light");
    const resize = () => setSmall(window.innerWidth <= 800);
    resize();
    window.addEventListener("resize", resize);
    const listener = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "k") {
        e.preventDefault();
        setPalette((v) => !v);
      }
      if (e.key === "Escape") setPalette(false);
    };
    window.addEventListener("keydown", listener);
    return () => {
      window.removeEventListener("keydown", listener);
      window.removeEventListener("resize", resize);
    };
  }, []);
  useEffect(() => {
    document.documentElement.dataset.theme = light ? "light" : "dark";
    localStorage.setItem("p2-theme", light ? "light" : "dark");
  }, [light]);
  function go(i: number) {
    setPage(i);
    history.pushState(
      { page: i },
      "",
      PAGE_PATHS[i] + (mode === "synthetic" ? "?mode=synthetic" : ""),
    );
    setMenu(false);
    setPalette(false);
    setSearch("");
  }
  function changeMode(next: Mode) {
    if (presenting && next === "real") return;
    setMode(next);
    history.replaceState(
      { page },
      "",
      PAGE_PATHS[page] + (next === "synthetic" ? "?mode=synthetic" : ""),
    );
  }
  return (
    <>
      <a className="skip" href="#workspace">
        Aller au contenu
      </a>
      <aside
        inert={small && !menu}
        className={menu ? "sidebar open" : "sidebar"}
      >
        <a href="#workspace" className="brand">
          <div className="brand-symbol">
            <Atom />
          </div>
          <span>
            dermascan<span className="brand-ai">ai</span>
            <small>RESEARCH PLATFORM / P2</small>
          </span>
        </a>
        <div className="workspace-chip">
          <span className="dot" />
          Local research workspace<span className="kbd">R.07</span>
        </div>
        <p className="nav-label">EXPLORER</p>
        <nav aria-label="Navigation principale">
          {pages.map(([name, Icon], i) => (
            <button
              key={name}
              onClick={() => go(i)}
              aria-current={page === i ? "page" : undefined}
            >
              <Icon size={18} />
              <span>{name}</span>
              {page === i && <span className="nav-indicator" />}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="safety">
            <ShieldCheck size={18} />
            <div>
              Données sous contrôle<small>Localhost · aucune télémétrie</small>
            </div>
          </div>
          <p>
            Prototype académique
            <br />
            Ne constitue pas un diagnostic
          </p>
          <a href="/api/docs" target="_blank" rel="noreferrer">
            Contrats API <ArrowUpRight size={13} />
          </a>
        </div>
      </aside>
      <div className="shell">
        <header className="topbar">
          <button
            className="icon mobile"
            aria-label="Ouvrir la navigation"
            onClick={() => setMenu(!menu)}
          >
            <PanelLeft size={20} />
          </button>
          <span className="crumb">
            Research <ChevronRight size={13} />{" "}
            <strong>{pages[page][0]}</strong>
          </span>
          <div className="header-tools">
            <button
              className="search-button"
              aria-label="Rechercher un espace"
              onClick={() => setPalette(true)}
            >
              <Search size={16} /> <span>Rechercher un espace</span>
              <kbd>Ctrl K</kbd>
            </button>
            <button
              className="icon"
              aria-label={
                light ? "Activer le mode sombre" : "Activer le mode clair"
              }
              onClick={() => setLight(!light)}
            >
              {light ? <Moon size={18} /> : <Sun size={18} />}
            </button>
          </div>
        </header>
        <main id="workspace">
          <div className="contextbar">
            <span className="eyebrow">
              <span className="dot" /> EVIDENCE BEFORE INFERENCE
            </span>
            <div
              className="mode-switch"
              role="group"
              aria-label="Espace de données"
            >
              <button
                aria-pressed={mode === "real"}
                disabled={presenting}
                onClick={() => changeMode("real")}
              >
                Données réelles
              </button>
              <button
                aria-pressed={mode === "synthetic"}
                onClick={() => changeMode("synthetic")}
              >
                Démo synthétique
              </button>
            </div>
          </div>
          {modeReady ? (
            <>
              {mode === "synthetic" && (
                <div className="notice demo" role="status">
                  DÉMONSTRATION SYNTHÉTIQUE — formes générées et résultats du
                  smoke test Python. Aucun résultat clinique.
                </div>
              )}
              <div key={page}>
                <div className="page-heading">
                  <div>
                    <p className="eyebrow">
                      DERMASCANAI / {String(page + 1).padStart(2, "0")}
                    </p>
                    <h1>{pages[page][0]}</h1>
                    <p className="subtitle">
                      {
                        [
                          "Observer les données. Comprendre les liens. Construire la preuve.",
                          "Une lecture précise des sources, de leurs droits et de leurs limites.",
                          "Des hypothèses visuelles à examiner, jamais des identités cliniques confirmées.",
                          "Des décisions traçables. Des désaccords visibles. Une reprise sans perte.",
                          "Des annotations de surface, sans reconstruction anatomique.",
                          "La rigueur du moteur Python, sans chiffres inventés.",
                          "Chaque étape reliée à ses preuves et à ses dépendances.",
                          "La science reste vérifiable, du protocole aux livrables.",
                        ][page]
                      }
                    </p>
                  </div>
                  <button
                    className="button secondary"
                    onClick={() => client.invalidateQueries()}
                  >
                    <RefreshCw size={15} />
                    Actualiser
                  </button>
                </div>
                <div className="presentation-bar">
                  {!presenting ? (
                    <button onClick={presentation}>
                      Présenter la démo synthétique
                    </button>
                  ) : (
                    <>
                      <strong>VISITE SYNTHÉTIQUE · {page + 1} / 8</strong>
                      <button
                        disabled={page === 0}
                        onClick={() => go(page - 1)}
                      >
                        Étape précédente
                      </button>
                      <button
                        disabled={page === 7}
                        onClick={() => go(page + 1)}
                      >
                        Étape suivante
                      </button>
                      <button
                        onClick={() => {
                          setPresenting(false);
                          if (document.fullscreenElement)
                            void document.exitFullscreen();
                        }}
                      >
                        Quitter la présentation
                      </button>
                    </>
                  )}
                  <span role="status">{presentationMessage}</span>
                </div>
                {page === 0 && <HomeHero go={go} />}
                {overview.isError ? (
                  <ErrorState
                    error={overview.error}
                    retry={() => overview.refetch()}
                  />
                ) : overview.isPending ? (
                  <div className="skeleton" role="status">
                    Lecture des artefacts locaux…
                  </div>
                ) : (
                  <ReferenceGate mode={mode}>
                    {page === 0 && <Home summary={overview.data} go={go} />}
                    {page === 1 && (
                      <DatasetView summary={overview.data} mode={mode} />
                    )}
                    {page === 2 && <Universe mode={mode} />}
                    {page === 3 && <Review mode={mode} />}
                    {page === 4 && <Masks mode={mode} />}
                    {page === 5 && <Evaluation mode={mode} />}
                    {page === 6 && <PipelineView mode={mode} />}
                    {page === 7 && <Reports />}
                  </ReferenceGate>
                )}
              </div>
            </>
          ) : (
            <div style={{ minHeight: 700 }} role="status">
              Chargement de l’espace…
            </div>
          )}
          <footer>
            <span>DermaScanAI Research / P2</span>
            <label>
              <input
                type="checkbox"
                checked={animated}
                onChange={(e) => setAnimated(e.target.checked)}
              />{" "}
              Animations discrètes
            </label>
            <span>
              {overview.data?.test_frozen
                ? "Test approuvé, références contrôlées"
                : "Aucun test médical gelé"}
            </span>
          </footer>
        </main>
      </div>
      {palette && (
        <div className="modal-backdrop" onClick={() => setPalette(false)}>
          <div
            className="command-palette"
            role="dialog"
            aria-modal="true"
            aria-label="Palette de commandes"
            onKeyDown={(e) => {
              if (e.key === "Tab") {
                const nodes =
                  e.currentTarget.querySelectorAll<HTMLElement>("button,input");
                const first = nodes[0],
                  last = nodes[nodes.length - 1];
                if (e.shiftKey && document.activeElement === first) {
                  e.preventDefault();
                  last.focus();
                } else if (!e.shiftKey && document.activeElement === last) {
                  e.preventDefault();
                  first.focus();
                }
              }
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <div className="palette-input">
              <Search />
              <input
                autoFocus
                aria-label="Rechercher un espace"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Aller à un espace…"
              />
              <button
                onClick={() => setPalette(false)}
                aria-label="Fermer la palette"
              >
                Échap
              </button>
            </div>
            {pages.map(
              ([name, Icon], i) =>
                name.toLowerCase().includes(search.toLowerCase()) && (
                  <button key={name} onClick={() => go(i)}>
                    <Icon size={18} />
                    {name}
                    <ChevronRight size={15} />
                  </button>
                ),
            )}
          </div>
        </div>
      )}
    </>
  );
}
export default function ResearchApp({
  initialPage = 0,
}: {
  initialPage?: number;
}) {
  const [client] = useState(() => new QueryClient());
  return (
    <QueryClientProvider client={client}>
      <App initialPage={initialPage} />
    </QueryClientProvider>
  );
}
