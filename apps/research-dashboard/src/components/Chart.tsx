"use client";
import { useEffect, useRef } from "react";
import * as echarts from "echarts/core";
import { BarChart, LineChart, HeatmapChart } from "echarts/charts";
import {
  GridComponent,
  TooltipComponent,
  VisualMapComponent,
} from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
import type { EChartsCoreOption } from "echarts/core";
echarts.use([
  BarChart,
  LineChart,
  HeatmapChart,
  GridComponent,
  TooltipComponent,
  VisualMapComponent,
  CanvasRenderer,
]);
export default function Chart({
  option,
  label,
}: {
  option: EChartsCoreOption;
  label: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!ref.current) return;
    const chart = echarts.init(ref.current);
    const apply = () => {
      const color =
        document.documentElement.dataset.theme === "light"
          ? "#334a57"
          : "#b9c9d2";
      const line =
        getComputedStyle(document.documentElement)
          .getPropertyValue("--line")
          .trim() || "#263944";
      const styleAxis = (value: unknown): unknown => {
        if (Array.isArray(value)) return value.map(styleAxis);
        if (!value || typeof value !== "object") return value;
        const axis = value as Record<string, unknown>;
        return {
          ...axis,
          axisLabel: { ...(axis.axisLabel as object), color },
          splitLine: {
            ...(axis.splitLine as object),
            lineStyle: { color: line },
          },
        };
      };
      chart.setOption({
        ...option,
        animation: false,
        xAxis: styleAxis(option.xAxis),
        yAxis: styleAxis(option.yAxis),
        textStyle: {
          fontFamily: "Arial",
          color,
        },
      });
    };
    apply();
    const theme = new MutationObserver(apply);
    theme.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["data-theme"],
    });
    const resize = new ResizeObserver(() => chart.resize());
    resize.observe(ref.current);
    return () => {
      resize.disconnect();
      theme.disconnect();
      chart.dispose();
    };
  }, [option]);
  return <div ref={ref} className="chart" role="img" aria-label={label} />;
}
