"use client";
import { useState } from "react";
import dynamic from "next/dynamic";
import { api, type Mode } from "@/lib/api";
import { useData, ErrorState, Empty, SpaceIntro } from "./shared";
import { useReference, referenceUrl } from "./ReferenceGate";

export default function Masks({ mode }: { mode: Mode }) {
  const reference = useReference();
  const q = useData<{
    summary: unknown;
    detail?: {
      width: number;
      height: number;
      bounding_box_xyxy: number[] | null;
      foreground_pixels: number;
      connected_components: number;
    };
    image: string | null;
  }>("masks?mode=" + mode);
  const [opacity, setOpacity] = useState(0.45),
    [zoom, setZoom] = useState(1),
    [contour, setContour] = useState(false),
    [bbox, setBbox] = useState(true);
  return (
    <>
      <SpaceIntro eyebrow="04 / MASK LABORATORY" title="Voir la surface, pas inventer la profondeur" description="Les contours, boîtes et opacités rendent les annotations lisibles tout en conservant leur provenance et leurs limites." meta={mode === "synthetic" ? "Masque synthétique" : "Données réservées"} />
      <div className="notice">
        Masques de surface uniquement. Aucune mesure de profondeur ni
        performance de segmentation inventée.
      </div>
      {q.isError ? (
        <ErrorState error={q.error} retry={() => q.refetch()} />
      ) : q.data?.image ? (
        <section className="panel">
          <div className="filters">
            <label>
              <input
                type="checkbox"
                checked={contour}
                onChange={(e) => setContour(e.target.checked)}
              />{" "}
              Contour du masque
            </label>
            <label>
              <input
                type="checkbox"
                checked={bbox}
                onChange={(e) => setBbox(e.target.checked)}
              />{" "}
              Boîte englobante
            </label>
            <label>
              Opacité
              <input
                type="range"
                min="0"
                max="1"
                step=".05"
                value={opacity}
                onChange={(e) => setOpacity(Number(e.target.value))}
              />
            </label>
            <label>
              Zoom
              <input
                type="range"
                min="1"
                max="3"
                step=".1"
                value={zoom}
                onChange={(e) => setZoom(Number(e.target.value))}
              />
            </label>
          </div>
          <div className="mask-overlay">
            <div style={{ transform: `scale(${zoom})` }}>
              <img
                src={referenceUrl(
                  `/api/v1/images/${q.data.image}?mode=${mode}`,
                  reference,
                )}
                alt={
                  mode === "synthetic"
                    ? "Forme originale synthétique"
                    : "Photographie autorisée, entraînement uniquement"
                }
              />
              <img
                className="mask-layer"
                style={{ opacity }}
                src={referenceUrl(
                  `/api/v1/images/${q.data.image}?mode=${mode}&mask=true&contour=${contour}`,
                  reference,
                )}
                alt={
                  mode === "synthetic"
                    ? "Masque synthétique"
                    : "Masque de recherche lié à la photographie"
                }
              />
              {bbox && q.data.detail?.bounding_box_xyxy && (
                <svg
                  className="mask-box"
                  viewBox={`0 0 ${q.data.detail.width} ${q.data.detail.height}`}
                  aria-label="Boîte englobante calculée du masque"
                  role="img"
                >
                  <rect
                    x={q.data.detail.bounding_box_xyxy[0]}
                    y={q.data.detail.bounding_box_xyxy[1]}
                    width={
                      q.data.detail.bounding_box_xyxy[2] -
                      q.data.detail.bounding_box_xyxy[0]
                    }
                    height={
                      q.data.detail.bounding_box_xyxy[3] -
                      q.data.detail.bounding_box_xyxy[1]
                    }
                    fill="none"
                    stroke="#edc16c"
                    strokeWidth="2"
                  />
                </svg>
              )}
            </div>
          </div>
          <p>
            {q.data.detail?.width} × {q.data.detail?.height} px ·{" "}
            {q.data.detail?.foreground_pixels} pixels annotés ·{" "}
            {q.data.detail?.connected_components} composantes connexes.
          </p>
        </section>
      ) : (
        <Empty title="Visualisation individuelle réelle en attente">
          Les agrégats des 10 015 masques sont disponibles. La liaison
          individuelle des droits et de la provenance est exigée avant
          affichage.
        </Empty>
      )}
      <section className="panel">
        <h2 className="scientific-heading">Morphologie calculée par Python</h2>
        <pre>{JSON.stringify(q.data?.summary, null, 2)}</pre>
      </section>
    </>
  );
}
