"use client";
import dynamic from "next/dynamic";
import { useEffect, useRef, useState } from "react";
import type { EChartsCoreOption } from "echarts/core";
const Chart = dynamic(() => import("./Chart"), { ssr: false });

/** Reserve chart geometry while deferring work outside the viewport. */
export default function VisibleChart(props: {
  option: EChartsCoreOption;
  label: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const [visible, setVisible] = useState(false);
  useEffect(() => {
    if (!ref.current) return;
    if (typeof IntersectionObserver === "undefined") {
      setVisible(true);
      return;
    }
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.intersectionRatio >= 0.1)) {
          setVisible(true);
          observer.disconnect();
        }
      },
      { threshold: 0.1 },
    );
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, []);
  return (
    <div ref={ref} style={{ minHeight: 260 }}>
      {visible ? (
        <Chart {...props} />
      ) : (
        <div className="chart" role="img" aria-label={props.label} />
      )}
    </div>
  );
}
