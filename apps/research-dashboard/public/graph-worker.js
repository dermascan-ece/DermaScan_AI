import { layoutGraph } from "./layout-kernel.js";
self.onmessage = ({ data }) => {
  try {
    const positions = new Float32Array(
      layoutGraph(data.count, data.edges).flat(),
    );
    self.postMessage({ positions }, [positions.buffer]);
  } catch {
    self.postMessage({
      error: "Invalid graphical input; use the 2D alternative.",
    });
  }
};
