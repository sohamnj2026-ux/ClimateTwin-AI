import RiskHistoryChart from "./RiskHistoryChart";

const formatNum = (val, digits = 0) => {
  const n = Number(val);
  return Number.isFinite(n) ? n.toFixed(digits) : "0";
};

const getRiskTone = (score) => {
  const v = Number(score) || 0;
  if (v >= 75) return "danger";
  if (v >= 50) return "warning";
  if (v >= 30) return "moderate";
  return "good";
};

export default function HistoricalRiskPage({
  records = [],
  summary = null,
  activeFarm = null,
  farms = [],
  selectedFarmFilter = "",
  onSelectFarmFilter,
  onRecordAssessment,
  onRefresh,
  loading = false,
  message = ""
}) {
  const hasData = summary?.has_data !== false && records.length > 0;

  const currentRisk = summary?.current_risk ?? (records.length > 0 ? records[records.length - 1].crop_failure_risk : 0);
  const prevRisk = summary?.previous_risk ?? (records.length > 1 ? records[records.length - 2].crop_failure_risk : currentRisk);
  const riskChange = summary?.risk_change ?? (currentRisk - prevRisk);
  const pctChange = summary?.percentage_change ?? (prevRisk > 0 ? ((riskChange / prevRisk) * 100) : 0);
  const trend = summary?.trend_direction ?? (riskChange > 3 ? "Increasing" : riskChange < -3 ? "Decreasing" : "Stable");
  const avgRisk = summary?.average_risk ?? currentRisk;
  const dominantRisk = summary?.dominant_historical_risk ?? "Climate Stress";

  const historyPoints = summary?.history_points || records.map((r) => ({
    date: r.timestamp ? new Date(r.timestamp).toLocaleDateString("en-IN", { day: "2-digit", month: "short" }) : `Record #${r.id}`,
    risk: r.crop_failure_risk,
    anomaly: r.climate_anomaly_score,
    resilience: r.crop_resilience,
    crop: r.crop_name
  }));

  return (
    <div className="page-content">
      <div className="page-header">
        <div>
          <span className="eyebrow">CLIMATETWIN / HISTORICAL RISK TRACKING</span>
          <div className="page-title-row">
            <h1>Historical Risk Tracking & Analytics</h1>
            <span className="page-badge">
              {records.length} Recorded Assessments
            </span>
          </div>
          <p>
            Track long-term trajectory of the Composite Crop Failure Risk Index, detect resilience degradation, and observe multi-season climate stress trends.
          </p>
        </div>

        <div className="header-action-group">
          <button
            type="button"
            className="primary-button"
            onClick={onRecordAssessment}
            disabled={loading}
          >
            {loading ? "Recording Observation..." : "✦ Record Current Assessment"}
          </button>
          <button
            type="button"
            className="secondary-button"
            onClick={onRefresh}
            disabled={loading}
          >
            ↻ Refresh Data
          </button>
        </div>
      </div>

      {message && (
        <div className="status-toast good">
          <span>✓</span>
          <p>{message}</p>
        </div>
      )}

      {/* Filter bar */}
      <div className="history-filter-bar">
        <div className="filter-item">
          <label>Filter by Farm Profile:</label>
          <select
            value={selectedFarmFilter}
            onChange={(e) => onSelectFarmFilter(e.target.value)}
          >
            <option value="">All Farms (Aggregate History)</option>
            {farms.map((f) => (
              <option key={f.id} value={f.id}>
                {f.name} ({f.location})
              </option>
            ))}
          </select>
        </div>
        {activeFarm && (
          <div className="active-farm-indicator">
            <span>Active Farm:</span>
            <strong>{activeFarm.name}</strong>
          </div>
        )}
      </div>

      {/* Metric Cards Grid */}
      <div className="history-metrics-grid">
        <div className="metric-card">
          <div className="metric-card-head">
            <span className="metric-icon">△</span>
            <span>Current Risk Score</span>
          </div>
          <strong>{formatNum(currentRisk, 1)}<small>/100</small></strong>
          <span className={`metric-label ${getRiskTone(currentRisk)}`}>
            {currentRisk >= 75 ? "Severe" : currentRisk >= 50 ? "High" : currentRisk >= 30 ? "Moderate" : "Low Risk"}
          </span>
        </div>

        <div className="metric-card">
          <div className="metric-card-head">
            <span className="metric-icon">◷</span>
            <span>Previous Assessment</span>
          </div>
          <strong>{formatNum(prevRisk, 1)}<small>/100</small></strong>
          <span className="metric-label good">
            Prior Observation
          </span>
        </div>

        <div className="metric-card">
          <div className="metric-card-head">
            <span className="metric-icon">⇅</span>
            <span>Risk Change</span>
          </div>
          <strong className={riskChange > 0 ? "text-danger" : "text-good"}>
            {riskChange >= 0 ? "+" : ""}{formatNum(riskChange, 1)} pts
          </strong>
          <span className={`metric-label ${riskChange > 0 ? "danger" : "good"}`}>
            {riskChange >= 0 ? "+" : ""}{formatNum(pctChange, 1)}% shift
          </span>
        </div>

        <div className="metric-card">
          <div className="metric-card-head">
            <span className="metric-icon">∿</span>
            <span>Trend Direction</span>
          </div>
          <strong>{trend}</strong>
          <span className={`metric-label ${trend === "Increasing" ? "danger" : trend === "Decreasing" ? "good" : "moderate"}`}>
            {trend === "Increasing" ? "Deteriorating ↑" : trend === "Decreasing" ? "Improving ↓" : "Stable ↔"}
          </span>
        </div>

        <div className="metric-card">
          <div className="metric-card-head">
            <span className="metric-icon">⌀</span>
            <span>Average Risk</span>
          </div>
          <strong>{formatNum(avgRisk, 1)}<small>/100</small></strong>
          <span className="metric-label moderate">Historical Baseline</span>
        </div>

        <div className="metric-card">
          <div className="metric-card-head">
            <span className="metric-icon">⚠</span>
            <span>Dominant Stress Driver</span>
          </div>
          <strong style={{ fontSize: "16px" }}>{dominantRisk}</strong>
          <span className="metric-label warning">Primary Vulnerability</span>
        </div>
      </div>

      {/* Chart Section */}
      <section className="dashboard-section" style={{ marginTop: "32px" }}>
        <div className="section-heading">
          <div>
            <span className="eyebrow">TIME-SERIES VISUALIZATION</span>
            <h2>Risk Trajectory Over Time (Chart.js Engine)</h2>
            <p>
              Composite Crop Failure Risk Index (red filled curve) and Climate Anomaly Score (blue dashed line) logged to the database.
            </p>
          </div>
        </div>

        <div className="chart-card-wrapper">
          {hasData ? (
            <RiskHistoryChart historyPoints={historyPoints} />
          ) : (
            <div className="empty-card" style={{ padding: "60px 20px" }}>
              <p>No historical time-series points recorded yet.</p>
              <button
                type="button"
                className="primary-button"
                style={{ marginTop: "16px" }}
                onClick={onRecordAssessment}
              >
                Log First Assessment
              </button>
            </div>
          )}
        </div>
      </section>

      {/* History Records Table */}
      <section className="dashboard-section" style={{ marginTop: "36px" }}>
        <div className="section-heading">
          <div>
            <span className="eyebrow">AUDIT TRAIL</span>
            <h2>Recorded Risk Observations ({records.length})</h2>
          </div>
        </div>

        {records.length === 0 ? (
          <div className="empty-card">
            No logged records match this filter. Use &quot;Record Current Assessment&quot; to log observations into the database.
          </div>
        ) : (
          <div className="history-table-container">
            <table className="history-table">
              <thead>
                <tr>
                  <th>Timestamp</th>
                  <th>Farm ID</th>
                  <th>Evaluated Crop</th>
                  <th>Failure Risk Index</th>
                  <th>Risk Level</th>
                  <th>Dominant Risk</th>
                  <th>Climate Anomaly</th>
                  <th>Soil Stress</th>
                  <th>Temp / Rain</th>
                </tr>
              </thead>
              <tbody>
                {records.map((rec) => {
                  const riskVal = Number(rec.crop_failure_risk) || 0;
                  return (
                    <tr key={rec.id}>
                      <td className="timestamp-cell">
                        {rec.timestamp
                          ? new Date(rec.timestamp).toLocaleString("en-IN", {
                              day: "2-digit",
                              month: "short",
                              year: "numeric",
                              hour: "2-digit",
                              minute: "2-digit"
                            })
                          : `Entry #${rec.id}`}
                      </td>
                      <td>{rec.farm_id ? `Farm #${rec.farm_id}` : "Zone Profile"}</td>
                      <td className="crop-cell">
                        <strong>{rec.crop_name || "Bajra"}</strong>
                      </td>
                      <td className="risk-score-cell">
                        <div className="table-risk-bar">
                          <div
                            className={`table-risk-fill ${getRiskTone(riskVal)}`}
                            style={{ width: `${Math.min(100, Math.max(0, riskVal))}%` }}
                          />
                        </div>
                        <span>{formatNum(riskVal, 1)}</span>
                      </td>
                      <td>
                        <span className={`table-badge ${getRiskTone(riskVal)}`}>
                          {rec.risk_level || "Moderate"}
                        </span>
                      </td>
                      <td>{rec.dominant_risk || "Normal"}</td>
                      <td>{formatNum(rec.climate_anomaly_score, 1)}/100</td>
                      <td>{formatNum(rec.soil_stress, 1)}/100</td>
                      <td className="weather-sub-cell">
                        {formatNum(rec.temperature, 1)}°C | {formatNum(rec.rainfall, 1)}mm
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
