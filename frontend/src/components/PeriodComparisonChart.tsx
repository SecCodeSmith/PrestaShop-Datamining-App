import ReactECharts from "echarts-for-react";

import type { ComparisonSeries } from "../types";

const CURRENT = "#1f77d6";
const PREVIOUS = "#aecbea";

export default function PeriodComparisonChart({ data }: { data: ComparisonSeries }) {
  const option = {
    tooltip: {
      trigger: "axis",
    },
    legend: {
      data: ["Sprzedaż", "Sprzedaż (poprzedni okres)"],
      right: 10,
      top: 0,
    },
    grid: { left: 48, right: 20, top: 40, bottom: 60 },
    xAxis: {
      type: "category",
      boundaryGap: false,
      data: data.labels,
      axisLabel: { rotate: 30 },
    },
    yAxis: {
      type: "value",
      splitLine: { lineStyle: { color: "#eef1f5" } },
    },
    series: [
      {
        name: "Sprzedaż",
        type: "line",
        data: data.current,
        smooth: false,
        symbol: "circle",
        symbolSize: 6,
        lineStyle: { width: 2.4, color: CURRENT },
        itemStyle: { color: CURRENT },
        areaStyle: { color: "rgba(31,119,214,0.06)" },
      },
      {
        name: "Sprzedaż (poprzedni okres)",
        type: "line",
        data: data.previous,
        smooth: false,
        symbol: "circle",
        symbolSize: 6,
        lineStyle: { width: 2.4, color: PREVIOUS },
        itemStyle: { color: PREVIOUS },
      },
    ],
  };

  return <ReactECharts option={option} style={{ height: 420, width: "100%" }} notMerge />;
}
