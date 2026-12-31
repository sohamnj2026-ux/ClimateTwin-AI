import { useEffect, useState } from "react";
import FarmMapPicker from "./FarmMapPicker";

const SOIL_TYPES = [
  "Loamy",
  "Clayey",
  "Sandy",
  "Alluvial",
  "Black",
  "Red",
  "Laterite"
];

const SEASONS = ["Kharif", "Rabi", "Zaid"];

const CROPS = [
  "Bajra",
  "Jowar",
  "Rice",
  "Wheat",
  "Maize",
  "Cotton",
  "Soybean",
  "Groundnut",
  "Chickpea",
  "Pigeon Pea"
];

export default function FarmProfilePage({
  farms = [],
  activeFarm,
  onSaveFarm,
  onDeleteFarm,
  onApplyToSession,
  indianStates = [],
  loading = false,
  message = ""
}) {
  const [editingFarmId, setEditingFarmId] = useState(null);
  const [formData, setFormData] = useState({
    name: "Kisan Swaraj Farm",
    farmer_name: "Ramesh Patil",
    location: "Maharashtra",
    state: "Maharashtra",
    district: "Aurangabad",
    latitude: 19.7515,
    longitude: 75.7139,
    farm_area: 4.5,
    soil_type: "Loamy",
    ph: 6.7,
    nitrogen: 65.0,
    phosphorus: 42.0,
    potassium: 48.0,
    soil_moisture: 55.0,
    irrigation_available: true,
    current_crop: "Bajra",
    current_crop_stage: "Vegetative",
    season: "Kharif"
  });

  const [formError, setFormError] = useState("");
  useEffect(() => {
  if (
    editingFarmId !== null &&
    !farms.some(
      (farm) => Number(farm.id) === Number(editingFarmId)
    )
  ) {
    setEditingFarmId(null);
    setFormError("");
  }
}, [farms, editingFarmId]);

  const handleCoordinateSelect = (lat, lon) => {
    setFormData((prev) => ({
      ...prev,
      latitude: lat,
      longitude: lon
    }));
  };

  const handleInputChange = (field, value) => {
    setFormData((prev) => ({
      ...prev,
      [field]: value
    }));
  };

  const handleEditClick = (farm) => {
    setEditingFarmId(farm.id);
    setFormData({
      name: farm.name || "Farm",
      farmer_name: farm.farmer_name || "",
      location: farm.location || farm.state || "Maharashtra",
      state: farm.state || farm.location || "Maharashtra",
      district: farm.district || "",
      latitude: Number(farm.latitude) || 19.7515,
      longitude: Number(farm.longitude) || 75.7139,
      farm_area: Number(farm.farm_area) || 5.0,
      soil_type: farm.soil_type || "Loamy",
      ph: Number(farm.ph) || 6.7,
      nitrogen: Number(farm.nitrogen) || 60.0,
      phosphorus: Number(farm.phosphorus) || 45.0,
      potassium: Number(farm.potassium) || 50.0,
      soil_moisture: Number(farm.soil_moisture) || 55.0,
      irrigation_available: Boolean(farm.irrigation_available),
      current_crop: farm.current_crop || "Bajra",
      current_crop_stage: farm.current_crop_stage || "Vegetative",
      season: farm.season || "Kharif"
    });
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleReset = () => {
    setEditingFarmId(null);
    setFormData({
      name: "New Farm",
      farmer_name: "",
      location: "Maharashtra",
      state: "Maharashtra",
      district: "",
      latitude: 19.7515,
      longitude: 75.7139,
      farm_area: 5.0,
      soil_type: "Loamy",
      ph: 6.7,
      nitrogen: 60.0,
      phosphorus: 45.0,
      potassium: 50.0,
      soil_moisture: 55.0,
      irrigation_available: true,
      current_crop: "Bajra",
      current_crop_stage: "Vegetative",
      season: "Kharif"
    });
    setFormError("");
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.name.trim()) {
      setFormError("Please enter a farm name.");
      return;
    }
    setFormError("");
    await onSaveFarm(formData, editingFarmId);
    if (!editingFarmId) {
      handleReset();
    }
  };

  return (
    <div className="page-content">
      <div className="page-header">
        <div>
          <span className="eyebrow">CLIMATETWIN / FARM PROFILE</span>
          <div className="page-title-row">
            <h1>Farm Profile & Geographic Intelligence</h1>
            {activeFarm && (
              <span className="page-badge active-farm-badge">
                Active: {activeFarm.name}
              </span>
            )}
          </div>
          <p>
            Configure your farm location, interactive boundary coordinates, soil chemistry, and crop season to calibrate precision climate decision-support.
          </p>
        </div>
      </div>

      {message && (
        <div className="status-toast good">
          <span>✓</span>
          <p>{message}</p>
        </div>
      )}

      {/* Active Farm Status Banner */}
      <div className="active-farm-banner">
        <div className="banner-left">
          <span className="banner-icon">🗺</span>
          <div>
            <strong>
              {activeFarm ? activeFarm.name : "Session Profile: Regional Zone Default"}
            </strong>
            <p>
              {activeFarm
                ? `Location: ${activeFarm.location} · Area: ${activeFarm.farm_area} acres · Soil: ${activeFarm.soil_type} (pH ${activeFarm.ph}) · Crop: ${activeFarm.current_crop}`
                : "No saved farm currently activated. Select a saved farm profile below to instantly load its soil baseline into your active session."}
            </p>
          </div>
        </div>
        {activeFarm && (
          <button
            type="button"
            className="secondary-button"
            onClick={() => onApplyToSession(activeFarm)}
          >
            ↻ Re-Apply to Session
          </button>
        )}
      </div>

      {/* Map & Form Grid */}
      <div className="farm-layout-grid">
        {/* Left: Interactive Leaflet Map */}
        <div className="farm-map-card">
          <FarmMapPicker
            latitude={formData.latitude}
            longitude={formData.longitude}
            onLocationSelect={handleCoordinateSelect}
          />
        </div>

        {/* Right: Farm Profile Form */}
        <div className="farm-form-card">
          <div className="section-heading">
            <div>
              <span className="eyebrow">
                {editingFarmId ? "EDIT FARM PROFILE" : "CREATE FARM PROFILE"}
              </span>
              <h2>{editingFarmId ? "Update Farm Details" : "Register New Farm"}</h2>
            </div>
          </div>

          {formError && (
            <div className="alert">
              <span>!</span>
              <p>{formError}</p>
            </div>
          )}

          <form onSubmit={handleSubmit} className="farm-profile-form">
            <div className="form-row-2">
              <div className="form-group">
                <label>Farm Name *</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Green Valley Farm"
                  value={formData.name}
                  onChange={(e) => handleInputChange("name", e.target.value)}
                />
              </div>

              <div className="form-group">
                <label>Farmer Name</label>
                <input
                  type="text"
                  placeholder="Farmer name"
                  value={formData.farmer_name}
                  onChange={(e) => handleInputChange("farmer_name", e.target.value)}
                />
              </div>
            </div>

            <div className="form-row-3">
              <div className="form-group">
                <label>State / Region</label>
                <select
                  value={formData.location}
                  onChange={(e) => {
                    handleInputChange("location", e.target.value);
                    handleInputChange("state", e.target.value);
                  }}
                >
                  {indianStates.map((st) => (
                    <option key={st} value={st}>
                      {st}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label>District</label>
                <input
                  type="text"
                  placeholder="District"
                  value={formData.district}
                  onChange={(e) => handleInputChange("district", e.target.value)}
                />
              </div>

              <div className="form-group">
                <label>Farm Area (Acres)</label>
                <input
                  type="number"
                  step="0.1"
                  min="0.1"
                  max="10000"
                  value={formData.farm_area}
                  onChange={(e) => handleInputChange("farm_area", Number(e.target.value))}
                />
              </div>
            </div>

            <div className="form-row-2">
              <div className="form-group">
                <label>Latitude (°N)</label>
                <input
                  type="number"
                  step="0.0001"
                  value={formData.latitude}
                  onChange={(e) => handleInputChange("latitude", Number(e.target.value))}
                />
              </div>

              <div className="form-group">
                <label>Longitude (°E)</label>
                <input
                  type="number"
                  step="0.0001"
                  value={formData.longitude}
                  onChange={(e) => handleInputChange("longitude", Number(e.target.value))}
                />
              </div>
            </div>

            <div className="form-divider">
              <span>SOIL BASELINE & CHEMISTRY</span>
            </div>

            <div className="form-row-3">
              <div className="form-group">
                <label>Soil Type</label>
                <select
                  value={formData.soil_type}
                  onChange={(e) => handleInputChange("soil_type", e.target.value)}
                >
                  {SOIL_TYPES.map((st) => (
                    <option key={st} value={st}>
                      {st}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label>Soil pH (0 - 14)</label>
                <input
                  type="number"
                  step="0.1"
                  min="3"
                  max="10"
                  value={formData.ph}
                  onChange={(e) => handleInputChange("ph", Number(e.target.value))}
                />
              </div>

              <div className="form-group">
                <label>Moisture (%)</label>
                <input
                  type="number"
                  step="1"
                  min="0"
                  max="100"
                  value={formData.soil_moisture}
                  onChange={(e) => handleInputChange("soil_moisture", Number(e.target.value))}
                />
              </div>
            </div>

            <div className="form-row-3">
              <div className="form-group">
                <label>Nitrogen N (kg/ha)</label>
                <input
                  type="number"
                  step="1"
                  min="0"
                  max="300"
                  value={formData.nitrogen}
                  onChange={(e) => handleInputChange("nitrogen", Number(e.target.value))}
                />
              </div>

              <div className="form-group">
                <label>Phosphorus P (kg/ha)</label>
                <input
                  type="number"
                  step="1"
                  min="0"
                  max="200"
                  value={formData.phosphorus}
                  onChange={(e) => handleInputChange("phosphorus", Number(e.target.value))}
                />
              </div>

              <div className="form-group">
                <label>Potassium K (kg/ha)</label>
                <input
                  type="number"
                  step="1"
                  min="0"
                  max="250"
                  value={formData.potassium}
                  onChange={(e) => handleInputChange("potassium", Number(e.target.value))}
                />
              </div>
            </div>

            <div className="form-divider">
              <span>CROP & SEASON</span>
            </div>

            <div className="form-row-3">
              <div className="form-group">
                <label>Current Crop</label>
                <select
                  value={formData.current_crop}
                  onChange={(e) => handleInputChange("current_crop", e.target.value)}
                >
                  {CROPS.map((cr) => (
                    <option key={cr} value={cr}>
                      {cr}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label>Current Season</label>
                <select
                  value={formData.season}
                  onChange={(e) => handleInputChange("season", e.target.value)}
                >
                  {SEASONS.map((se) => (
                    <option key={se} value={se}>
                      {se}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group checkbox-group">
                <label className="checkbox-label">
                  <input
                    type="checkbox"
                    checked={formData.irrigation_available}
                    onChange={(e) =>
                      handleInputChange("irrigation_available", e.target.checked)
                    }
                  />
                  <span>Irrigation Available</span>
                </label>
              </div>
            </div>

            <div className="form-actions-bar">
              <button
                type="submit"
                className="primary-button"
                disabled={loading}
              >
                {loading
                  ? "Saving Profile..."
                  : editingFarmId
                  ? "Update Farm Profile"
                  : "Save Farm Profile"}
              </button>

              <button
                type="button"
                className="secondary-button"
                onClick={() => onApplyToSession(formData)}
              >
                Apply Parameters to Current Session
              </button>

              {editingFarmId && (
                <button
                  type="button"
                  className="secondary-button"
                  onClick={handleReset}
                >
                  Cancel Edit
                </button>
              )}
            </div>
          </form>
        </div>
      </div>

      {/* Saved Farms Section */}
      <section className="dashboard-section" style={{ marginTop: "40px" }}>
        <div className="section-heading">
          <div>
            <span className="eyebrow">PERSISTENT REPOSITORY</span>
            <h2>Registered Farm Profiles ({farms.length})</h2>
          </div>
        </div>

        {farms.length === 0 ? (
          <div className="empty-card">
            No registered farm profiles found. Fill out the form above and click &quot;Save Farm Profile&quot; to store your farm in the PostgreSQL / SQLite database.
          </div>
        ) : (
          <div className="saved-farms-grid">
            {farms.map((farm) => {
              const isActive = activeFarm && activeFarm.id === farm.id;
              return (
                <div
                  key={farm.id}
                  className={`farm-card ${isActive ? "active-border" : ""}`}
                >
                  <div className="farm-card-head">
                    <div>
                      <span className="eyebrow">{farm.location}</span>
                      <h3>{farm.name}</h3>
                      {farm.farmer_name && (
                        <span className="farmer-name">Farmer: {farm.farmer_name}</span>
                      )}
                    </div>
                    {isActive ? (
                      <span className="active-tag">Active</span>
                    ) : (
                      <button
                        type="button"
                        className="mini-activate-btn"
                        onClick={() => onApplyToSession(farm)}
                      >
                        Activate
                      </button>
                    )}
                  </div>

                  <div className="farm-card-metrics">
                    <div className="farm-metric">
                      <span>Area</span>
                      <strong>{farm.farm_area} ac</strong>
                    </div>
                    <div className="farm-metric">
                      <span>Soil</span>
                      <strong>{farm.soil_type}</strong>
                    </div>
                    <div className="farm-metric">
                      <span>pH</span>
                      <strong>{farm.ph}</strong>
                    </div>
                    <div className="farm-metric">
                      <span>N-P-K</span>
                      <strong>
                        {farm.nitrogen}-{farm.phosphorus}-{farm.potassium}
                      </strong>
                    </div>
                  </div>

                  <div className="farm-card-coords">
                    <span>📍 Coords:</span>
                    <span>
                      {Number(farm.latitude).toFixed(4)}°N, {Number(farm.longitude).toFixed(4)}°E
                    </span>
                  </div>

                  <div className="farm-card-actions">
                    <button
                      type="button"
                      className="text-btn"
                      onClick={() => handleEditClick(farm)}
                    >
                      ✏ Edit
                    </button>
                    <button
                      type="button"
                      className="text-btn danger"
                      onClick={() => onDeleteFarm(farm.id)}
                    >
                      🗑 Delete
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
