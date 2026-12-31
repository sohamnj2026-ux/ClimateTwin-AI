
import { useEffect, useRef } from "react";
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  LineController,
  Title,
  Tooltip,
  Legend,
  Filler
} from "chart.js";

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  LineController,
  Title,
  Tooltip,
  Legend,
  Filler
);

export default function RiskHistoryChart({ historyPoints = [] }) {
  const canvasRef = useRef(null);
  const chartInstanceRef = useRef(null);

  useEffect(() => {
    if (!canvasRef.current) return;

    // Destroy any existing chart before creating another.
    if (chartInstanceRef.current) {
      chartInstanceRef.current.destroy();
      chartInstanceRef.current = null;
    }

    if (!Array.isArray(historyPoints) || historyPoints.length === 0) {
      return;
    }

    const labels = historyPoints.map(
      (item, idx) => item?.date || `Pt ${idx + 1}`
    );

    const riskData = historyPoints.map(
      (item) => Number(item?.risk) || 0
    );

    const anomalyData = historyPoints.map(
      (item) => Number(item?.anomaly) || 0
    );

    const resilienceData = historyPoints.map(
      (item) => Number(item?.resilience) || 0
    );

    const ctx = canvasRef.current.getContext("2d");

    const riskGradient = ctx.createLinearGradient(0, 0, 0, 320);
    riskGradient.addColorStop(0, "rgba(239, 68, 68, 0.35)");
    riskGradient.addColorStop(1, "rgba(239, 68, 68, 0.0)");

    const resilienceGradient = ctx.createLinearGradient(0, 0, 0, 320);
    resilienceGradient.addColorStop(0, "rgba(16, 185, 129, 0.2)");
    resilienceGradient.addColorStop(1, "rgba(16, 185, 129, 0.0)");

    chartInstanceRef.current = new ChartJS(canvasRef.current, {
      type: "line",
      data: {
        labels,
        datasets: [
          {
            label: "Crop Failure Risk Index (0-100)",
            data: riskData,
            borderColor: "#ef4444",
            backgroundColor: riskGradient,
            fill: true,
            tension: 0.3,
            borderWidth: 2.5,
            pointBackgroundColor: "#ef4444",
            pointBorderColor: "#ffffff",
            pointRadius: 4,
            pointHoverRadius: 7
          },
          {
            label: "Climate Anomaly Score (0-100)",
            data: anomalyData,
            borderColor: "#38bdf8",
            borderDash: [5, 4],
            backgroundColor: "transparent",
            tension: 0.3,
            borderWidth: 2,
            pointBackgroundColor: "#38bdf8",
            pointRadius: 3,
            pointHoverRadius: 6
          },
          {
            label: "Crop Resilience (0-100)",
            data: resilienceData,
            borderColor: "#10b981",
            backgroundColor: resilienceGradient,
            fill: false,
            tension: 0.3,
            borderWidth: 1.5,
            pointBackgroundColor: "#10b981",
            pointRadius: 3,
            pointHoverRadius: 5
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: {
          mode: "index",
          intersect: false
        },
        scales: {
          y: {
            min: 0,
            max: 100,
            grid: {
              color: "rgba(255, 255, 255, 0.08)"
            },
            ticks: {
              color: "#94a3b8",
              callback: (value) => `${value}`
            },
            title: {
              display: true,
              text: "Index Score (0 - 100)",
              color: "#64748b",
              font: { size: 11 }
            }
          },
          x: {
            grid: {
              color: "rgba(255, 255, 255, 0.05)"
            },
            ticks: {
              color: "#94a3b8",
              font: { size: 11 }
            }
          }
        },
        plugins: {
          legend: {
            position: "top",
            labels: {
              color: "#cbd5e1",
              boxWidth: 14,
              boxHeight: 14,
              usePointStyle: true,
              pointStyle: "circle",
              font: {
                size: 12,
                family: "Inter, sans-serif"
              }
            }
          },
          tooltip: {
            backgroundColor: "rgba(15, 23, 42, 0.95)",
            titleColor: "#f8fafc",
            bodyColor: "#cbd5e1",
            borderColor: "rgba(255, 255, 255, 0.15)",
            borderWidth: 1,
            padding: 12,
            callbacks: {
              afterLabel: (ctx) => {
                const item = historyPoints[ctx.dataIndex];

                if (ctx.datasetIndex === 0 && item?.crop) {
                  return ` Crop: ${item.crop}`;
                }

                return "";
              }
            }
          }
        }
      }
    });

    return () => {
      if (chartInstanceRef.current) {
        chartInstanceRef.current.destroy();
        chartInstanceRef.current = null;
      }
    };
  }, [historyPoints]);

  return (
    <div
      className="risk-chart-container"
      style={{
        width: "100%",
        height: "340px",
        position: "relative"
      }}
    >
      <canvas ref={canvasRef} />
    </div>
  );
}
