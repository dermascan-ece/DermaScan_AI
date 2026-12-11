// Pure graphical arrangement shared by the real Worker and its regression tests.
export function layoutGraph(count, edges) {
  if (!Number.isInteger(count) || count < 0 || count > 100000)
    throw Error("Invalid node count");
  const parent = Int32Array.from({ length: count }, (_, i) => i);
  const find = (a) => {
    while (parent[a] !== a) {
      parent[a] = parent[parent[a]];
      a = parent[a];
    }
    return a;
  };
  for (const [a, b] of edges) {
    if (
      !Number.isInteger(a) ||
      !Number.isInteger(b) ||
      a < 0 ||
      b < 0 ||
      a >= count ||
      b >= count
    )
      throw Error("Invalid edge");
    parent[find(a)] = find(b);
  }
  const groups = new Map();
  return Array.from({ length: count }, (_, i) => {
    const group = find(i);
    if (!groups.has(group)) groups.set(group, groups.size);
    const cluster = groups.get(group),
      angle = i * 2.3999632297,
      radius = 0.3 + Math.sqrt(i % 60) * 0.12;
    return [
      Math.cos(cluster * 1.7) * 3 + Math.cos(angle) * radius,
      Math.sin(cluster * 1.7) * 2 + Math.sin(angle) * radius,
      Math.sin(i * 0.73) * 0.7 + Math.cos(cluster) * 1.5,
    ];
  });
}
