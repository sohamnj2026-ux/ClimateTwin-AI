import { useEffect, useRef } from "react";
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  LineController,
  BarController,
  Tooltip,
  Legend,
  Filler
} from "chart.js";

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  LineController,
  BarController,
  Tooltip,
  Legend,
  Filler
);

export default function TrendChart({
  type = "line",
  labels = [],
  datasets = [],
  height = 300,
  yMin,
  yMax,
  yLabel = "",
  emptyMessage = "No chart data available yet."
}) {
  const canvasRef = useRef(null);
  const chartRef = useRef(null);

  useEffect(() => {
    if (chartRef.current) {
      chartRef.current.destroy();
      chartRef.current = null;
    }

    if (!canvasRef.current || !labels.length || !datasets.length) return undefined;

    chartRef.current = new ChartJS(canvasRef.current, {
      type,
      data: { labels, datasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: {
            position: "top",
            labels: {
              color: "#cbd5e1",
              usePointStyle: true,
              boxWidth: 8,
              padding: 18
            }
          },
          tooltip: {
            backgroundColor: "rgba(15, 23, 42, 0.96)",
            titleColor: "#f8fafc",
            bodyColor: "#cbd5e1",
            padding: 12
          }
        },
        scales: {
          x: {
            grid: { color: "rgba(255,255,255,0.05)" },
            ticks: { color: "#94a3b8", maxRotation: 0 }
          },
          y: {
            beginAtZero: yMin === undefined,
            min: yMin,
            max: yMax,
            grid: { color: "rgba(255,255,255,0.07)" },
            ticks: { color: "#94a3b8" },
            title: {
              display: Boolean(yLabel),
              text: yLabel,
              color: "#94a3b8"
            }
          }
        }
      }
    });

    return () => {
      if (chartRef.current) {
        chartRef.current.destroy();
        chartRef.current = null;
      }
    };
  }, [type, labels, datasets, yMin, yMax, yLabel]);

  if (!labels.length || !datasets.length) {
    return <div className="chart-empty-state">{emptyMessage}</div>;
  }

  return (
    <div className="trend-chart-canvas" style={{ height }}>
      <canvas ref={canvasRef} />
    </div>
  );
}
