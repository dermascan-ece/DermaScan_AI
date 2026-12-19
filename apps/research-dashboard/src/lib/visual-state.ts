export const SPACE_DESCRIPTORS = [
  { id: "command", title: "Command Center", purpose: "Observer les données et leurs preuves." },
  { id: "dataset", title: "Dataset Intelligence", purpose: "Lire les sources, licences et limites." },
  { id: "universe", title: "Similarity Universe", purpose: "Explorer des hypothèses visuelles." },
  { id: "review", title: "Revue collaborative", purpose: "Tracer les décisions et désaccords." },
  { id: "masks", title: "Mask Laboratory", purpose: "Inspecter les annotations de surface." },
  { id: "evaluation", title: "Evaluation Studio", purpose: "Présenter les résultats vérifiés." },
  { id: "pipeline", title: "Pipeline Explorer", purpose: "Relier chaque étape à sa preuve." },
  { id: "reports", title: "Rapports & preuves", purpose: "Conserver les livrables reproductibles." },
] as const;

export const VIEWPORTS = [320, 375, 390, 430, 768, 1024, 1366, 1440, 1920, 2560] as const;

export function clampPage(page: number) {
  return Math.max(0, Math.min(SPACE_DESCRIPTORS.length - 1, Math.trunc(page)));
}

export function nextPage(page: number, direction: -1 | 1) {
  return clampPage(page + direction);
}

export function isCompactViewport(width: number) {
  return Number.isFinite(width) && width <= 800;
}

export function safeRatio(value: number, total: number) {
  if (!Number.isFinite(value) || !Number.isFinite(total) || total <= 0) return 0;
  return Math.max(0, Math.min(1, value / total));
}
