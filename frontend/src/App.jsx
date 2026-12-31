import { useEffect, useState } from "react";
import "./App.css";
import FarmProfilePage from "./components/FarmProfilePage";
import HistoricalRiskPage from "./components/HistoricalRiskPage";
import TrendChart from "./components/TrendChart";

const API = import.meta.env.VITE_API_BASE_URL || "http://localhost:5000";

const INDIAN_STATES = [
  "Maharashtra",
  "Madhya Pradesh",
  "Gujarat",
  "Karnataka",
  "Rajasthan",
  "Punjab",
  "Haryana",
  "Uttar Pradesh",
  "Andhra Pradesh",
  "Tamil Nadu",
  "Telangana",
  "Bihar",
  "West Bengal",
  "Odisha"
];

const NAV_ITEMS = [
  { id: "dashboard", label: "Dashboard", icon: "⌂" },
  { id: "climate", label: "Climate Intelligence", icon: "◉" },
  { id: "crop", label: "Crop Analysis", icon: "⌁" },
  { id: "risk", label: "Risk Analysis", icon: "△" },
  { id: "whatif", label: "What-If Simulator", icon: "◇" },
  { id: "assistant", label: "AI Farmer Assistant", icon: "✦" },
  { id: "farm", label: "Farm Profile", icon: "🗺" },
  { id: "history", label: "Historical Risk", icon: "📈" }
];

const DEFAULT_SOIL = {
  nitrogen: 90,
  phosphorus: 42,
  potassium: 43,
  ph: 6.7,
  moisture: 55,
  soil_type: "Loamy"
};

const DEFAULT_CLIMATE = {
  temperature: 23.1,
  humidity: 38,
  rainfall: 38,
  location: "Maharashtra"
};

const DEFAULT_WEATHER = {
  source: "not_loaded",
  current: {
    temperature: 23.1,
    humidity: 38,
    precipitation: 0,
    rain: 0,
    wind_speed: 10
  },
  forecast: []
};

const formatNumber = (value, digits = 0) => {
  const n = Number(value);
  if (!Number.isFinite(n)) return "0";
  return n.toFixed(digits);
};

const clamp = (value, min = 0, max = 100) => {
  const n = Number(value);
  if (!Number.isFinite(n)) return min;
  return Math.max(min, Math.min(max, n));
};

const firstFinite = (...values) => {
  for (const value of values) {
    const n = Number(value);
    if (Number.isFinite(n)) return n;
  }
  return 0;
};

const riskLevel = (score) => {
  const value = Number(score) || 0;
  if (value >= 75) return "Severe";
  if (value >= 50) return "High";
  if (value >= 30) return "Moderate";
  return "Low";
};

const riskTone = (score) => {
  const value = Number(score) || 0;
  if (value >= 75) return "danger";
  if (value >= 50) return "warning";
  if (value >= 30) return "moderate";
  return "good";
};

const cropEmoji = (crop = "") => {
  const map = {
    Rice: "🌾",
    Wheat: "🌾",
    Maize: "🌽",
    Bajra: "🌾",
    Jowar: "🌾",
    Cotton: "🌿",
    Soybean: "🫘",
    Groundnut: "🥜",
    Chickpea: "🫘",
    "Pigeon Pea": "🌱",
    Coffee: "☕",
    Jute: "🌿",
    Papaya: "🍈",
    Mango: "🥭",
    Muskmelon: "🍈"
  };

  return map[crop] || "🌱";
};

const extractCropName = (value, fallback = "Bajra") => {
  if (typeof value === "string" && value.trim()) {
    return value.trim();
  }

  if (value && typeof value === "object") {
    const nested =
      value.crop ??
      value.name ??
      value.label ??
      value.crop_name ??
      value.recommended_crop ??
      value.best_crop;

    if (typeof nested === "string" && nested.trim()) {
      return nested.trim();
    }

    if (nested && typeof nested === "object") {
      return extractCropName(nested, fallback);
    }
  }

  return fallback;
};

const extractScore = (value, fallback = 0) => {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }

  if (typeof value === "string" && value.trim()) {
    const n = Number(value);
    if (Number.isFinite(n)) return n;
  }

  if (value && typeof value === "object") {
    const candidate =
      value.score ??
      value.suitability ??
      value.failure_risk ??
      value.risk ??
      value.confidence ??
      value.value;

    const n = Number(candidate);

    if (Number.isFinite(n)) return n;
  }

  return fallback;
};

const safeText = (value, fallback = "—") => {
  if (value === null || value === undefined || value === "") {
    return fallback;
  }

  if (
    typeof value === "string" ||
    typeof value === "number"
  ) {
    return String(value);
  }

  if (typeof value === "boolean") {
    return value ? "Yes" : "No";
  }

  if (Array.isArray(value)) {
    return value
      .map((item) => safeText(item, ""))
      .filter(Boolean)
      .join(", ");
  }

  if (typeof value === "object") {
    const preferred =
      value.crop ??
      value.name ??
      value.label ??
      value.prediction ??
      value.value ??
      value.result;

    if (
      preferred !== undefined &&
      preferred !== null &&
      typeof preferred !== "object"
    ) {
      return String(preferred);
    }

    try {
      return JSON.stringify(value);
    } catch {
      return fallback;
    }
  }

  return String(value);
};

function App() {
  const [page, setPage] = useState("dashboard");
  const [location, setLocation] = useState("Maharashtra");
  const [climate, setClimate] = useState(DEFAULT_CLIMATE);
  const [soil, setSoil] = useState(DEFAULT_SOIL);
  const [weather, setWeather] = useState(DEFAULT_WEATHER);
  const [anomaly, setAnomaly] = useState(null);
  const [risk, setRisk] = useState(null);
  const [riskAssessment, setRiskAssessment] = useState(null);
  const [riskAssessed, setRiskAssessed] = useState(false);
  const [selectedRiskCrop, setSelectedRiskCrop] = useState("Bajra");
  const [riskSeason, setRiskSeason] = useState("Kharif");
  const [riskLoading, setRiskLoading] = useState(false);
  const [riskError, setRiskError] = useState("");
  const [cropRecommendation, setCropRecommendation] = useState(null);
  const [cropSeason, setCropSeason] = useState("Kharif");
  const [irrigationAvailable, setIrrigationAvailable] = useState(null);
  const [cropLoading, setCropLoading] = useState(false);
  const [cropError, setCropError] = useState("");
  const [availableCrops, setAvailableCrops] = useState([
    "Bajra", "Jowar", "Rice", "Wheat", "Maize", "Cotton",
    "Soybean", "Groundnut", "Chickpea", "Pigeon Pea"
  ]);
  const [dashboardChartView, setDashboardChartView] = useState("weather");
  const [dashboardData, setDashboardData] = useState(null);
  const [weatherLoading, setWeatherLoading] = useState(false);
  const [error, setError] = useState("");
  const [lastUpdated, setLastUpdated] = useState(null);

  const [rainfallChange, setRainfallChange] = useState(0);
  const [rainfallAdditionMm, setRainfallAdditionMm] = useState(0);
  const [temperatureChange, setTemperatureChange] = useState(0);
  const [scenarioPreset, setScenarioPreset] = useState("baseline");
  const [scenarioResult, setScenarioResult] = useState(null);
  const [scenarioLoading, setScenarioLoading] = useState(false);
  const [scenarioError, setScenarioError] = useState("");

  const [assistantQuestion, setAssistantQuestion] = useState("");
  const [assistantAnswer, setAssistantAnswer] = useState("");
  const [assistantLoading, setAssistantLoading] = useState(false);

  const [plantImage, setPlantImage] = useState(null);
  const [plantPreview, setPlantPreview] = useState("");
  const [plantResult, setPlantResult] = useState(null);
  const [plantLoading, setPlantLoading] = useState(false);
  const [plantError, setPlantError] = useState("");
    // Farm Profile State
  const [farms, setFarms] = useState([]);
  const [activeFarm, setActiveFarm] = useState(null);
  const [farmLoading, setFarmLoading] = useState(false);
  const [farmMessage, setFarmMessage] = useState("");

  // Historical Risk State
  const [historyRecords, setHistoryRecords] = useState([]);
  const [historySummary, setHistorySummary] = useState(null);
  const [selectedFarmFilter, setSelectedFarmFilter] = useState("");
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyMessage, setHistoryMessage] = useState("");

  useEffect(() => {
    loadLocationData(location);
  }, [location]);
    // Load saved farm profiles when the application starts
  useEffect(() => {
    loadFarms();
    fetch(`${API}/api/crops`)
      .then((response) => response.ok ? response.json() : Promise.reject())
      .then((data) => {
        if (Array.isArray(data.crops) && data.crops.length) {
          setAvailableCrops(data.crops.map((item) => item.crop));
        }
      })
      .catch(() => {});
  }, []);

  function syncFarmSelectors(farm) {
    if (farm?.season && ["Kharif", "Rabi", "Zaid"].includes(farm.season)) {
      setCropSeason(farm.season);
      setRiskSeason(farm.season);
    }
    if (farm?.current_crop) {
      setSelectedRiskCrop(farm.current_crop);
    }
  }

  // Load historical records whenever Historical Risk is opened
  // or the active farm changes while viewing that page
  useEffect(() => {
    if (page === "history") {
      loadHistory();
    }
  }, [page, activeFarm?.id]);

  async function loadLocationData(selectedLocation) {
    setWeatherLoading(true);
    setError("");
    setRiskAssessed(false);

    try {
      const weatherResponse = await fetch(
        `${API}/api/weather?location=${encodeURIComponent(selectedLocation)}`
      );

      if (weatherResponse.ok) {
        const weatherPayload = await weatherResponse.json();
        const weatherData =
          weatherPayload?.weather ||
          weatherPayload;

        setWeather(weatherData);

        const current = weatherData.current || {};

        setClimate((previous) => ({
          ...previous,
          location: selectedLocation,
          temperature: firstFinite(
            current.temperature,
            current.temperature_2m,
            previous.temperature
          ),
          humidity: firstFinite(
            current.humidity,
            current.relative_humidity_2m,
            previous.humidity
          ),
          rainfall: firstFinite(
            weatherData.seven_day_rainfall,
            weatherData.rainfall,
            previous.rainfall
          )
        }));
      }

      const dashboardResponse = await fetch(
        `${API}/api/dashboard?location=${encodeURIComponent(selectedLocation)}`
      );


      if (dashboardResponse.ok) {
        const responseData = await dashboardResponse.json();
        const dashboard = responseData.dashboard || responseData;

        setDashboardData(dashboard);

        if (dashboard.weather) {
          setWeather(dashboard.weather);
        }

        if (dashboard.soil) {
          setSoil((previous) => ({
            ...previous,
            ...dashboard.soil
          }));
        }

        if (dashboard.climate_anomaly) {
          setAnomaly(dashboard.climate_anomaly);
        }

        if (dashboard.risk) {
          setRisk(dashboard.risk);
        }

        if (dashboard.best_crop) {
          setCropRecommendation(dashboard.best_crop);
        }

        if (dashboard.farm) {
          setActiveFarm(dashboard.farm);
          syncFarmSelectors(dashboard.farm);
        }

        if (dashboard.weather?.current) {
          const current = dashboard.weather.current;

          setClimate((previous) => ({
            ...previous,
            temperature: firstFinite(
              current.temperature,
              current.temperature_2m,
              previous.temperature
            ),
            humidity: firstFinite(
              current.humidity,
              current.relative_humidity_2m,
              previous.humidity
            ),
            rainfall: firstFinite(
              dashboard.weather.seven_day_rainfall,
              previous.rainfall
            ),
            location: selectedLocation
          }));
        }
      }


      const climateResponse = await fetch(
        `${API}/api/climate-intelligence?location=${encodeURIComponent(
          selectedLocation
        )}`
      );

      if (climateResponse.ok) {
        const climateData = await climateResponse.json();
        if (climateData.weather) {
          setWeather(climateData.weather);
        }
      }

      setLastUpdated(new Date());
    } catch {
      setError(
        "Unable to load live climate data. The interface is showing the latest available values."
      );
    } finally {
      setWeatherLoading(false);
    }
  }


  // FARM PROFILE API FUNCTIONS
  // ==============================

  async function loadFarms() {
    setFarmLoading(true);
    setFarmMessage("");

    try {
      const response = await fetch(`${API}/api/farms`);

      if (!response.ok) {
        throw new Error("Unable to load farms");
      }

      const data = await response.json();
      const farmList = data.farms || [];

      setFarms(farmList);

      const selectedFarm = activeFarm
        ? farmList.find(
            (farm) => Number(farm.id) === Number(activeFarm.id)
          ) || null
        : null;

      setActiveFarm(selectedFarm);
      if (selectedFarm) {
        syncFarmSelectors(selectedFarm);
      }
    } catch (error) {
      setFarmMessage(error.message);
    } finally {
      setFarmLoading(false);
    }
  }

  const saveFarm = async (formData, editingFarmId) => {
    setFarmLoading(true);
    setFarmMessage("");

    try {
      const isEditing = Boolean(editingFarmId);

      const response = await fetch(
        isEditing
          ? `${API}/api/farms/${editingFarmId}`
          : `${API}/api/farms`,
        {
          method: isEditing ? "PUT" : "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify(formData)
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.message || "Unable to save farm");
      }

      if (data.farm) {
        setActiveFarm(data.farm);
        syncFarmSelectors(data.farm);
      }

      await loadFarms();

      if (data.farm) {
        setActiveFarm(data.farm);
        syncFarmSelectors(data.farm);
      }

      setFarmMessage(
        isEditing
          ? "Farm profile updated successfully."
          : "Farm profile created successfully."
      );

      return true;
    } catch (error) {
      setFarmMessage(error.message);
      return false;
    } finally {
      setFarmLoading(false);
    }
  };

  const deleteFarm = async (farmId) => {
    setFarmLoading(true);
    setFarmMessage("");

    try {
      const response = await fetch(
        `${API}/api/farms/${farmId}`,
        { method: "DELETE" }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.message || "Unable to delete farm");
      }

      if (Number(activeFarm?.id) === Number(farmId)) {
        setActiveFarm(null);
      }

      await loadFarms();
      setFarmMessage("Farm profile deleted successfully.");
    } catch (error) {
      setFarmMessage(error.message);
    } finally {
      setFarmLoading(false);
    }
  };

  const applyFarmToSession = (farm) => {
    if (!farm) return;

    setActiveFarm(farm);
    syncFarmSelectors(farm);
    setRiskAssessed(false);
    setRiskAssessment(null);
    setCropRecommendation(null);

    if (farm.location) {
      setLocation(farm.location);
    }

    setSoil((previous) => ({
      ...previous,
      ph: farm.ph ?? previous.ph,
      nitrogen: farm.nitrogen ?? previous.nitrogen,
      phosphorus: farm.phosphorus ?? previous.phosphorus,
      potassium: farm.potassium ?? previous.potassium,
      moisture: farm.soil_moisture ?? previous.moisture,
      soil_type: farm.soil_type ?? previous.soil_type
    }));

    setFarmMessage("Active farm applied to the climate workspace.");
    setPage("dashboard");
  };


  // ==============================
  // HISTORICAL RISK API FUNCTIONS
  // ==============================

  async function loadHistory(farmId = selectedFarmFilter || activeFarm?.id || "") {
    setHistoryLoading(true);
    setHistoryMessage("");

    try {
      const params = new URLSearchParams({ limit: "100" });

      if (farmId) {
        params.set("farm_id", String(farmId));
      }

      const [recordsResponse, summaryResponse] = await Promise.all([
        fetch(`${API}/api/risk-history?${params.toString()}`),
        fetch(
          `${API}/api/history/summary${
            farmId ? `?farm_id=${encodeURIComponent(farmId)}` : ""
          }`
        )
      ]);

      if (!recordsResponse.ok || !summaryResponse.ok) {
        throw new Error("Unable to load historical risk data.");
      }

      const recordsData = await recordsResponse.json();
      const summaryData = await summaryResponse.json();

      setHistoryRecords(recordsData.records || []);
      setHistorySummary(summaryData);
    } catch (error) {
      setHistoryMessage(error.message);
    } finally {
      setHistoryLoading(false);
    }
  }

  const handleHistoryFarmFilter = (farmId) => {
    setSelectedFarmFilter(farmId);
    loadHistory(farmId);
  };

  const recordCurrentAssessment = async () => {
    if (!activeFarm?.id) {
      setHistoryMessage(
        "Select an active farm in Farm Profile before recording an assessment."
      );
      return;
    }

    setHistoryLoading(true);
    setHistoryMessage("");

    try {
      const response = await fetch(
        `${API}/api/dashboard?farm_id=${encodeURIComponent(activeFarm.id)}&record=true`
      );

      const data = await response.json();

      if (!response.ok || !data.success) {
        throw new Error(data.message || "Unable to record assessment.");
      }

      await loadHistory(activeFarm.id);
      setHistoryMessage("Current farm assessment recorded successfully.");
    } catch (error) {
      setHistoryMessage(error.message);
      setHistoryLoading(false);
    }
  };


  // ==============================
  // BASELINE CROP
  // ==============================

  const getBaselineCrop = () => {
    return extractCropName(
      cropRecommendation?.crop ??
        cropRecommendation?.top_recommendation?.crop ??
        cropRecommendation?.best_crop?.crop ??
        cropRecommendation?.best_crop ??
        cropRecommendation?.recommendations?.[0]?.crop ??
        cropRecommendation?.recommended_crop ??
        dashboardData?.best_crop?.crop ??
        dashboardData?.best_crop ??
        "Bajra"
    );
  };


  const getBaselineRisk = () => {
    return extractScore(
      risk?.crop_failure_risk ??
        risk?.score ??
        dashboardData?.risk?.crop_failure_risk ??
        dashboardData?.risk?.score
    );
  };

  const getBaselineSeason = () => {
  return cropSeason;
};

  const loadCropRecommendations = async () => {
    setCropLoading(true);
    setCropError("");
    if (irrigationAvailable === null) {
      setCropError("Please select whether irrigation is available before analyzing crops.");
      setCropLoading(false);
      return;
    }

    try {
      const response = await fetch(`${API}/api/crop-recommendation`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          location,
          season: cropSeason,
          soil: {
            ...soil,
            irrigation_available: irrigationAvailable
          }
          })
      });
      const data = await response.json();
      if (!response.ok || !data.success) {
        throw new Error(data.error || "Crop recommendation request failed.");
      }
      setCropRecommendation(data);
      setLastUpdated(new Date());
    } catch (requestError) {
      setCropError(requestError.message || "Unable to calculate crop recommendations.");
    } finally {
      setCropLoading(false);
    }
  };

  const runRiskAnalysis = async () => {
    setRiskLoading(true);
    setRiskError("");
    setRiskAssessed(false);

    try {
      const response = await fetch(`${API}/api/risk-analysis`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          location,
          crop: selectedRiskCrop,
          season: riskSeason,
          soil
        })
      });
      const data = await response.json();
      if (!response.ok || !data.success) {
        throw new Error(data.error || "Crop risk analysis request failed.");
      }
      setRiskAssessment(data);
      setRiskAssessed(true);
      setLastUpdated(new Date());
    } catch (requestError) {
      setRiskError(requestError.message || "Unable to calculate crop-specific risk.");
    } finally {
      setRiskLoading(false);
    }
  };

  const applyScenarioPreset = (preset) => {
    setScenarioPreset(preset);

    const presets = {
  baseline: {
    rainfall: 0,
    rainfallAdditionMm: 0,
    temperature: 0
  },
  drought: {
    rainfall: -50,
    rainfallAdditionMm: 0,
    temperature: 2
  },
  heavyRain: {
    rainfall: 50,
    rainfallAdditionMm: 20,
    temperature: 1
  },
  heatwave: {
    rainfall: -20,
    rainfallAdditionMm: 0,
    temperature: 5
  },
  compound: {
    rainfall: 50,
    rainfallAdditionMm: 20,
    temperature: 5
  }
};

    const selected = presets[preset] || presets.baseline;

    setRainfallChange(selected.rainfall);
    setRainfallAdditionMm(selected.rainfallAdditionMm);
    setTemperatureChange(selected.temperature);
    setScenarioResult(null);
    setScenarioError("");
  };

  const resetScenario = () => {
    setScenarioPreset("baseline");
    setRainfallChange(0);
    setTemperatureChange(0);
    setScenarioResult(null);
    setScenarioError("");
    setRainfallAdditionMm(0);
  };

  const getFreshBaseline = async () => {
    try {
      const response = await fetch(
        `${API}/api/weather?location=${encodeURIComponent(location)}`
      );

      if (!response.ok) {
        return {
          liveWeather: weather,
          liveClimate: climate
        };
      }

      const liveWeatherPayload = await response.json();
      const liveWeather =
        liveWeatherPayload?.weather ||
        liveWeatherPayload;
      const current = liveWeather.current || {};

      const liveClimate = {
        ...climate,
        location,
        temperature: firstFinite(
          current.temperature,
          current.temperature_2m,
          climate.temperature
        ),
        humidity: firstFinite(
          current.humidity,
          current.relative_humidity_2m,
          climate.humidity
        ),
        rainfall: firstFinite(
          liveWeather.seven_day_rainfall,
          liveWeather.rainfall,
          climate.rainfall
        )
      };

      setWeather(liveWeather);
      setClimate(liveClimate);

      return {
        liveWeather,
        liveClimate
      };
    } catch {
      return {
        liveWeather: weather,
        liveClimate: climate
      };
    }
  };

  const runScenario = async () => {
    setScenarioLoading(true);
    setScenarioError("");

    try {
      const { liveWeather, liveClimate } =
        await getFreshBaseline();

      const baselineCrop = getBaselineCrop();
      const baselineRisk = getBaselineRisk();
      const baselineSeason = getBaselineSeason();

      const response = await fetch(`${API}/api/what-if`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          location,

          climate: {
            ...liveClimate,
            temperature: firstFinite(
              liveClimate.temperature,
              climate.temperature
            ),
            rainfall: firstFinite(
              liveClimate.rainfall,
              climate.rainfall
            ),
            humidity: firstFinite(
              liveClimate.humidity,
              climate.humidity
            ),
            normal_temperature: firstFinite(
              liveClimate.normal_temperature,
              climate.normal_temperature,
              anomaly?.reference_normals?.normal_temperature ??
              anomaly?.historical_normals?.normal_temperature
            ),
            normal_rainfall: firstFinite(
              liveClimate.normal_rainfall,
              climate.normal_rainfall,
              anomaly?.historical_normals?.normal_7day_rainfall,
              100
            )
          },

          soil,

          season: baselineSeason,

          baseline_crop: baselineCrop,

          baseline_risk: baselineRisk,

          baseline_anomaly: anomaly || {},

          baseline_weather: liveWeather || {},

          rainfall_change: Number(rainfallChange),

          rainfall_addition_mm: Number(rainfallAdditionMm),

          temperature_change: Number(temperatureChange)
        })
      });

      if (!response.ok) {
        throw new Error("What-If simulation failed");
      }

      const data = await response.json();

      setScenarioResult({
  ...data,
  ml_support: data.ml_prediction
    ? {
        success: data.ml_prediction.model_status === "loaded",
        prediction: data.ml_prediction
      }
    : null
});
    } catch {
      setScenarioError(
        "The scenario could not be calculated. Please make sure the backend is running."
      );
    } finally {
      setScenarioLoading(false);
    }
  };

  const askAssistant = async () => {
    if (!assistantQuestion.trim()) return;

    setAssistantLoading(true);
    setAssistantAnswer("");

    try {
      const response = await fetch(`${API}/api/assistant`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          question: assistantQuestion,
          location,
          climate,
          soil,
          anomaly,
          risk,
          crop: getBaselineCrop()
        })
      });

      if (!response.ok) {
        throw new Error("Assistant request failed");
      }

      const data = await response.json();

      setAssistantAnswer(
        data.answer ||
          data.response ||
          data.message ||
          "I could not generate an answer right now."
      );
    } catch {
      setAssistantAnswer(
        "AI Farmer Assistant is temporarily unavailable. Please verify that the backend and Gemini configuration are running."
      );
    } finally {
      setAssistantLoading(false);
    }
  };

  const handlePlantImage = (event) => {
    const file = event.target.files?.[0];

    if (!file) return;

    setPlantImage(file);
    setPlantPreview(URL.createObjectURL(file));
    setPlantResult(null);
    setPlantError("");
  };

  const scanPlant = async () => {
    if (!plantImage) {
      setPlantError("Please select a plant image first.");
      return;
    }

    setPlantLoading(true);
    setPlantError("");

    try {
      const formData = new FormData();

      formData.append("image", plantImage);
      formData.append("location", location);
      formData.append("climate", JSON.stringify(climate));
      formData.append("soil", JSON.stringify(soil));

      const response = await fetch(
        `${API}/api/scan-plant`,
        {
          method: "POST",
          body: formData
        }
      );

      if (!response.ok) {
        throw new Error("Plant scan failed");
      }

      const data = await response.json();

      setPlantResult(data);
    } catch {
      setPlantError(
        "Plant analysis failed. Please verify the backend and Gemini configuration."
      );
    } finally {
      setPlantLoading(false);
    }
  };

  const renderForecast = () => {
    const forecast =
      weather?.forecast ||
      weather?.daily ||
      weather?.seven_day_forecast ||
      [];

    if (!Array.isArray(forecast) || forecast.length === 0) {
      return (
        <div className="empty-card">
          <span>No forecast data available.</span>
        </div>
      );
    }

    return (
      <div className="forecast-grid">
        {forecast.slice(0, 7).map((day, index) => {
          const date = day.date || day.time || "";

          const rain = firstFinite(
            day.precipitation_sum,
            day.rainfall,
            day.precipitation
          );

          const max = firstFinite(
            day.temperature_max,
            day.temp_max,
            day.temperature_2m_max
          );

          const min = firstFinite(
            day.temperature_min,
            day.temp_min,
            day.temperature_2m_min
          );

          return (
            <div
              className="forecast-card"
              key={`${date}-${index}`}
            >
              <span>
                {date && Number.isFinite(new Date(date).getTime())
                  ? new Date(date).toLocaleDateString("en-IN", { day: "2-digit", month: "short" })
                  : `Day ${index + 1}`}
              </span>

              <strong>{formatNumber(max, 0)}°</strong>

              <small>
                {formatNumber(min, 0)}° min
              </small>

              <div className="forecast-rain">
                💧 {formatNumber(rain, 1)} mm
              </div>
              {day.precipitation_probability !== undefined && (
                <small className="forecast-probability">Rain chance: {formatNumber(day.precipitation_probability)}%</small>
              )}
            </div>
          );
        })}
      </div>
    );
  };

  const renderDashboard = () => {
    const forecast = Array.isArray(weather?.forecast) ? weather.forecast.slice(0, 7) : [];
    const labels = forecast.map((day, index) => {
      const raw = day.date || day.time;
      return raw && raw !== `Day ${index + 1}`
        ? new Date(raw).toLocaleDateString("en-IN", { weekday: "short" })
        : `Day ${index + 1}`;
    });
    const cropRows = dashboardData?.top_recommendations || cropRecommendation?.recommendations || [];
    const riskSeries = risk?.forecast_series || dashboardData?.risk?.forecast_series || [];
    const riskLabels = riskSeries.map((_, index) => `Day ${index + 1}`);

    return (
      <div className="page-content">
        <PageHeader
          eyebrow="CLIMATETWIN / DASHBOARD"
          title="Agricultural Intelligence Dashboard"
          description="Explore live farm conditions, forecast trends, crop suitability and crop-risk signals in one place."
        />


        <section className="dashboard-section analytics-section">
          <div className="section-heading">
            <div>
              <span className="eyebrow">INTERACTIVE ANALYTICS</span>
              <h2>Explore farm intelligence</h2>
            </div>
            <div className="chart-tabs" role="group" aria-label="Dashboard chart selection">
              <button className={dashboardChartView === "weather" ? "active" : ""} onClick={() => setDashboardChartView("weather")}>Weather</button>
              <button className={dashboardChartView === "crops" ? "active" : ""} onClick={() => setDashboardChartView("crops")}>Crop suitability</button>
              <button className={dashboardChartView === "risk" ? "active" : ""} onClick={() => setDashboardChartView("risk")}>Risk outlook</button>
            </div>
          </div>

          {dashboardChartView === "weather" && (
            <div className="chart-grid-two">
              <div className="chart-panel">
                <div className="chart-panel-heading"><h3>7-Day Temperature</h3><span>°C</span></div>
                <TrendChart labels={labels} yLabel="Temperature (°C)" datasets={[
                  { label: "Maximum", data: forecast.map((day) => firstFinite(day.temp_max, day.temperature_max)), borderColor: "#f59e0b", backgroundColor: "rgba(245,158,11,0.12)", tension: 0.35, fill: true },
                  { label: "Minimum", data: forecast.map((day) => firstFinite(day.temp_min, day.temperature_min)), borderColor: "#38bdf8", backgroundColor: "rgba(56,189,248,0.08)", tension: 0.35, fill: true }
                ]} />
              </div>
              <div className="chart-panel">
                <div className="chart-panel-heading"><h3>Daily Rainfall Forecast</h3><span>mm</span></div>
                <TrendChart type="bar" labels={labels} yLabel="Rainfall (mm)" datasets={[
                  { label: "Expected rainfall", data: forecast.map((day) => firstFinite(day.precipitation_sum, day.rainfall)), backgroundColor: "rgba(56,189,248,0.72)", borderRadius: 7 }
                ]} />
              </div>
            </div>
          )}

          {dashboardChartView === "crops" && (
            <div className="chart-panel">
              <div className="chart-panel-heading"><h3>Crop suitability comparison</h3><span>Score / 100</span></div>
              <TrendChart type="bar" labels={cropRows.slice(0, 10).map((item) => item.crop)} yMin={0} yMax={100} yLabel="Suitability score" datasets={[
                { label: "Suitability", data: cropRows.slice(0, 10).map((item) => firstFinite(item.score, item.suitability)), backgroundColor: "rgba(16,185,129,0.72)", borderRadius: 7 }
              ]} emptyMessage="Crop ranking data will appear after running Crop Analysis." />
            </div>
          )}

          {dashboardChartView === "risk" && (
            <div className="chart-panel">
              <div className="chart-panel-heading"><h3>7-Day crop-risk outlook</h3><span>Index / 100</span></div>
              <TrendChart labels={riskLabels} yMin={0} yMax={100} yLabel="Risk index" datasets={[
                { label: "Forecast risk", data: riskSeries, borderColor: "#fb7185", backgroundColor: "rgba(251,113,133,0.16)", tension: 0.35, fill: true }
              ]} emptyMessage="Risk forecast will appear after risk analysis is calculated." />
            </div>
          )}
        </section>

        <div className="two-column-grid">
          <InfoCard title="Selected farm" icon="⌂" value={activeFarm?.name || location} description={`${activeFarm?.location || location} · ${activeFarm?.season || getBaselineSeason()} season`} />
          <InfoCard title="Decision support" icon="✦" value={`Recommended crop: ${getBaselineCrop()}`} description="Use Crop Analysis to compare crops and Risk Analysis to evaluate a selected crop under the current forecast and soil conditions." />
        </div>
        {error && <Alert message={error} />}
      </div>
    );
  };

  const renderClimate = () => {
    const current = weather?.current || {};
    const forecast = Array.isArray(weather?.forecast) ? weather.forecast.slice(0, 7) : [];
    const labels = forecast.map((day, index) => {
      const raw = day.date || day.time;
      return raw && !String(raw).startsWith("Day ")
        ? new Date(raw).toLocaleDateString("en-IN", { weekday: "short", day: "numeric" })
        : `Day ${index + 1}`;
    });

    return (
      <div className="page-content">
        <PageHeader eyebrow="CLIMATETWIN / CLIMATE INTELLIGENCE" title="Weather Forecast Intelligence" description="Monitor current temperature, humidity and wind, then explore the upcoming seven-day temperature and rainfall forecast." />
        <div className="dashboard-grid">
          <MetricCard title="Current temperature" value={`${formatNumber(current.temperature, 1)}°C`} label={current.condition || "Current conditions"} tone="good" icon={current.icon || "🌡"} />
          <MetricCard title="Humidity" value={`${formatNumber(current.humidity)}%`} label="Relative humidity" tone="moderate" icon="💧" />
          <MetricCard title="7-day rainfall" value={`${formatNumber(weather?.seven_day_rainfall, 1)} mm`} label="Forecast total" tone="moderate" icon="☔" />
          <MetricCard title="Wind speed" value={`${formatNumber(current.wind_speed, 1)} km/h`} label="Current wind" tone="good" icon="〰" />
        </div>

        <section className="dashboard-section">
          <div className="section-heading"><div><span className="eyebrow">FORECAST TRENDS</span><h2>Next 7 Days</h2></div><span className="weather-source-label">Source: {weather?.source === "open-meteo" ? "Open-Meteo live forecast" : weather?.source === "fallback" ? "Fallback weather data" : "Weather service"}</span></div>
          <div className="chart-grid-two">
            <div className="chart-panel">
              <div className="chart-panel-heading"><h3>Temperature outlook</h3><span>°C</span></div>
              <TrendChart labels={labels} yLabel="Temperature (°C)" datasets={[
                { label: "Maximum", data: forecast.map((day) => firstFinite(day.temp_max, day.temperature_max)), borderColor: "#f59e0b", backgroundColor: "rgba(245,158,11,0.12)", tension: 0.35, fill: true },
                { label: "Minimum", data: forecast.map((day) => firstFinite(day.temp_min, day.temperature_min)), borderColor: "#38bdf8", backgroundColor: "rgba(56,189,248,0.08)", tension: 0.35, fill: true }
              ]} />
            </div>
            <div className="chart-panel">
              <div className="chart-panel-heading"><h3>Daily rainfall forecast</h3><span>mm</span></div>
              <TrendChart type="bar" labels={labels} yLabel="Rainfall (mm)" datasets={[
                { label: "Rainfall", data: forecast.map((day) => firstFinite(day.precipitation_sum, day.rainfall)), backgroundColor: "rgba(56,189,248,0.72)", borderRadius: 7 }
              ]} />
            </div>
          </div>
        </section>

        <section className="dashboard-section">
          <div className="section-heading"><div><span className="eyebrow">DAILY FORECAST</span><h2>Weather by day</h2></div></div>
          {renderForecast()}
        </section>
        <div className="weather-note">This page presents weather observations and forecast information only. Crop suitability and agricultural risk assessments are available on their respective pages.</div>
      </div>
    );
  };

  const renderCropAdvisor = () => {
    const recommendation = cropRecommendation || {};
    const rankings = recommendation.recommendations || recommendation.rankings || recommendation.crops || dashboardData?.top_recommendations || [];
    const topRecommendation = recommendation.success
  ? (recommendation.top_recommendation || {})
  : (recommendation.best_crop || rankings[0] || dashboardData?.best_crop || {});
    const bestCrop = recommendation.success && !recommendation.top_recommendation
  ? "No compatible crop"
  : extractCropName(topRecommendation, getBaselineCrop());
    const topScore = extractScore(topRecommendation, 0);

    return (
      <div className="page-content">
        <PageHeader eyebrow="CLIMATETWIN / CROP ANALYSIS" title="Intelligent Crop Analysis" description="Find crops suited to the selected season using live weather forecasts, soil nutrients, pH, moisture and soil type." />

        <section className="analysis-control-panel">
          <div className="analysis-control-copy"><span className="eyebrow">ANALYSIS INPUTS</span><h2>Choose the growing season</h2><p>Recommendations use the selected farm's soil profile and the latest weather forecast for {location}.</p></div>
          <div className="analysis-controls">
            <label>
              Growing season
              <select
              className="page-select"
              value={cropSeason}
              onChange={(event) => setCropSeason(event.target.value)}
              >
                <option>Kharif</option>
                <option>Rabi</option>
                <option>Zaid</option>
                </select>
                </label>
                <label>
    Irrigation available?
    <select
      className="page-select"
      value={
        irrigationAvailable === null
          ? ""
          : irrigationAvailable ? "yes" : "no"
      }
      onChange={(event) => {
        setIrrigationAvailable(
          event.target.value === ""
            ? null
            : event.target.value === "yes"
        );
      }}
    >
      <option value="">Select availability</option>
      <option value="yes">Yes</option>
      <option value="no">No</option>
    </select>
  </label>
            <button
            className="primary-button"
            onClick={loadCropRecommendations}
            disabled={cropLoading}
            >
              {cropLoading ? "Analyzing conditions..." : "Analyze suitable crops"}
              </button>
          </div>
        </section>
        {cropError && <Alert message={cropError} />}

        <div className="advisor-hero">
          <div><span className="eyebrow">TOP CROP RECOMMENDATION</span><h2>{cropEmoji(bestCrop)} {bestCrop}</h2><p>{topRecommendation.explanation || (topRecommendation.reasons || []).join(" · ") || "Run the analysis to calculate a season-specific recommendation from current weather and soil conditions."}</p></div>
          <div className="advisor-score"><span>Suitability</span><strong>{formatNumber(topScore || topRecommendation.score || 0)}/100</strong></div>
        </div>

        <section className="dashboard-section">
          <div className="section-heading"><div><span className="eyebrow">SOIL & WEATHER INPUTS</span><h2>Conditions used in this analysis</h2></div></div>
          <div className="dashboard-grid">
            <MetricCard title="Temperature" value={`${formatNumber(weather?.current?.temperature ?? climate.temperature, 1)}°C`} label="Current weather" tone="good" icon="🌡" />
            <MetricCard title="7-day rainfall" value={`${formatNumber(weather?.seven_day_rainfall ?? climate.rainfall, 1)} mm`} label="Forecast accumulation" tone="moderate" icon="☔" />
            <MetricCard title="Soil pH" value={formatNumber(soil.ph, 1)} label={soil.soil_type || "Soil profile"} tone="good" icon="◈" />
            <MetricCard title="Soil moisture" value={`${formatNumber(soil.moisture)}%`} label="Farm soil profile" tone="good" icon="💧" />
            <MetricCard title="Nitrogen" value={`${formatNumber(soil.nitrogen)} kg/ha`} label="Soil nutrient" tone="good" icon="N" />
            <MetricCard title="Phosphorus / Potassium" value={`${formatNumber(soil.phosphorus)} / ${formatNumber(soil.potassium)}`} label="Soil nutrients" tone="good" icon="PK" />
          </div>
        </section>

        <section className="dashboard-section">
          <div className="section-heading"><div><span className="eyebrow">RANKED OPTIONS</span><h2>Crop suitability comparison</h2></div><span className="weather-source-label">Season: {cropSeason}</span></div>
          <div className="chart-panel">
            <TrendChart type="bar" labels={rankings.slice(0, 10).map((item) => item.crop)} yMin={0} yMax={100} yLabel="Suitability score / 100" datasets={[
              { label: "Crop suitability", data: rankings.slice(0, 10).map((item) => firstFinite(item.score, item.suitability)), backgroundColor: "rgba(16,185,129,0.75)", borderRadius: 7 }
            ]} emptyMessage="Select a season and run crop analysis to generate recommendations." />
          </div>
          <div className="crop-ranking-list">
            {rankings.length ? rankings.slice(0, 10).map((item, index) => {
              const crop = extractCropName(item, "Crop");
              const score = extractScore(item, 0);
              return <div className="crop-ranking-row" key={`${crop}-${index}`}>
                <div className="crop-rank-number">{String(index + 1).padStart(2, "0")}</div>
                <div className="crop-ranking-name"><span>{cropEmoji(crop)}</span><strong>{crop}</strong></div>
                <div className="crop-ranking-track"><div className="crop-ranking-fill" style={{ width: `${clamp(score)}%` }} /></div>
                <strong>{formatNumber(score)}/100</strong>
                <span className={`table-badge ${item.season_compatible ? "good" : "warning"}`}>{item.season_compatible ? "In season" : "Off-season"}</span>
              </div>;
            }) : <div className="empty-card">No crop ranking has been calculated yet. Run the analysis above.</div>}
          </div>
        </section>
      </div>
    );
  };

  const renderRisk = () => {
    const riskData = riskAssessed ? (riskAssessment?.risk || {}) : {};
    const climateRisk = Number(riskData.climate_risk) || 0;
    const soilRisk = Number(riskData.soil_risk) || 0;
    const cropRisk = Number(riskData.crop_vulnerability ?? riskData.crop_risk) || 0;
    const climateStress = Number(riskData.climate_stress) || 0;
    const resilience = Number(riskData.crop_resilience ?? Math.max(0, 100 - cropRisk)) || 0;
    const overall = Number(riskData.crop_failure_risk ?? riskData.score) || 0;
    const dominant = riskAssessment?.dominant_risk || riskData.dominant_risk || {};
    const dominantRisk = dominant?.name || dominant?.type || "Climate variability";
    const dominantScore = Number(dominant?.score ?? riskData.dominant_score) || 0;
    const forecastSeries = riskData.forecast_series || [];
    const comparisons = riskAssessment?.crop_comparisons || [];

    return (
      <div className="page-content">
        <PageHeader eyebrow="CLIMATETWIN / RISK ANALYSIS" title="Crop-Specific Risk Analysis" description="Estimate climate and soil risk for a selected crop and growing season using the local weather forecast and farm soil profile." />

        <section className="analysis-control-panel">
          <div className="analysis-control-copy"><span className="eyebrow">RISK SCENARIO</span><h2>Select crop and season</h2><p>Risk is recalculated for this exact crop, season, location and soil profile.</p></div>
          <div className="analysis-controls risk-controls">
            <label>Crop<select className="page-select" value={selectedRiskCrop} onChange={(event) => { setSelectedRiskCrop(event.target.value); setRiskAssessed(false); }}>
              {availableCrops.map((crop) => <option key={crop} value={crop}>{crop}</option>)}
            </select></label>
            <label>Season<select className="page-select" value={riskSeason} onChange={(event) => { setRiskSeason(event.target.value); setRiskAssessed(false); }}><option>Kharif</option><option>Rabi</option><option>Zaid</option></select></label>
            <button className="primary-button" onClick={runRiskAnalysis} disabled={riskLoading}>{riskLoading ? "Calculating risk..." : "Calculate crop risk"}</button>
          </div>
        </section>
        {riskError && <Alert message={riskError} />}

        {!riskAssessed ? (
          <div className="empty-card risk-empty-state">Choose a crop and season, then select <strong>Calculate crop risk</strong> to generate a crop-specific assessment.</div>
        ) : (
          <>
            <div className="risk-main-card">
              <div className="risk-score-line"><div><span className="eyebrow">{selectedRiskCrop.toUpperCase()} · {riskSeason.toUpperCase()} CROP FAILURE RISK INDEX</span><div className="risk-big-score">{formatNumber(overall)}<span>/100</span></div></div><div className={`risk-level ${riskTone(overall)}`}>{riskData.risk_level || "Not classified"}</div></div>
              <div className="risk-outlook">{riskData.risk_outlook || "Risk outlook unavailable."}</div>
              <div className="risk-confidence">Suitability score: <strong>{formatNumber(riskAssessment?.crop_suitability?.score ?? 0)}/100</strong> · Resilience: <strong>{riskData.resilience_level || "—"}</strong></div>
              {!riskAssessment?.season_compatible && <div className="weather-note">Season compatibility notice: {selectedRiskCrop} is not listed for {riskSeason} in the current crop database. Supported seasons: {(riskAssessment?.supported_seasons || []).join(", ") || "not specified"}.</div>}
            </div>

            <div className="risk-bars">
              <RiskBar title="Climate Anomaly Risk" score={climateRisk} weight="35%" />
              <RiskBar title="Soil Stress Risk" score={soilRisk} weight="25%" />
              <RiskBar title="Crop Vulnerability Risk" score={cropRisk} weight="25%" />
              <RiskBar title="Climate Stress Risk" score={climateStress} weight="15%" />
            </div>

            <div className="risk-highlight-grid">
              <RiskHighlight icon="☔" title="Dominant Risk" value={dominantRisk} detail={`${formatNumber(dominantScore)}/100`} />
              <RiskHighlight icon="🌾" title="Crop Resilience" value={`${formatNumber(resilience)}/100`} detail={riskData.resilience_level || "Resilience index"} />
              <RiskHighlight icon="◈" title="7-Day Risk Outlook" value={riskData.risk_outlook || "Stable"} detail={`Average ${formatNumber(riskData.forecast_average)}/100 · Peak ${formatNumber(riskData.forecast_peak)}/100`} />
            </div>

            <section className="dashboard-section"><div className="section-heading"><div><span className="eyebrow">FORECAST EXPOSURE</span><h2>7-Day crop-risk outlook</h2></div></div><div className="chart-panel"><TrendChart labels={forecastSeries.map((_, index) => `Day ${index + 1}`)} yMin={0} yMax={100} yLabel="Risk index / 100" datasets={[{ label: `${selectedRiskCrop} risk`, data: forecastSeries, borderColor: "#fb7185", backgroundColor: "rgba(251,113,133,0.16)", tension: 0.35, fill: true }]} /></div></section>

            <div className="two-column-grid">
              <section className="risk-panel"><div className="section-heading compact"><div><span className="eyebrow">RISK DRIVERS</span><h2>Why this crop is at risk</h2></div></div><div className="risk-reasons">{(riskData.risk_drivers || []).length ? riskData.risk_drivers.map((reason, index) => <div className="risk-reason" key={index}><span className="risk-reason-marker">{String(index + 1).padStart(2, "0")}</span><span>{safeText(reason)}</span></div>) : <div className="risk-reason">No major risk driver was returned by the engine.</div>}</div></section>
              <section className="risk-action-panel"><div className="section-heading compact"><div><span className="eyebrow">MITIGATION</span><h2>Recommended actions</h2></div></div><div className="risk-actions">{(riskData.recommended_actions || []).length ? riskData.recommended_actions.map((action, index) => <div className="risk-action" key={index}><span className="risk-action-number">{String(index + 1).padStart(2, "0")}</span><span>{safeText(action)}</span></div>) : <div className="risk-action">Continue monitoring local weather and soil moisture.</div>}</div></section>
            </div>

            <section className="dashboard-section"><div className="section-heading"><div><span className="eyebrow">CROP COMPARISON</span><h2>Risk under the same conditions</h2></div></div><div className="crop-ranking-list">{comparisons.slice(0, 10).map((item, index) => <div className="crop-ranking-row" key={item.crop}><div className="crop-rank-number">{String(index + 1).padStart(2, "0")}</div><div className="crop-ranking-name"><span>{cropEmoji(item.crop)}</span><strong>{item.crop}</strong></div><div className="crop-ranking-track"><div className="crop-ranking-fill" style={{ width: `${clamp(item.failure_risk)}%`, background: "#fb7185" }} /></div><strong>{formatNumber(item.failure_risk)}/100</strong><span className={`table-badge ${item.season_compatible ? riskTone(item.failure_risk) : "warning"}`}>{item.season_compatible ? item.risk_level : `Off-season · ${item.risk_level}`}</span></div>)}</div></section>
            <div className="risk-disclaimer">Decision-support note: this risk score is a scenario-based index, not a calibrated statistical probability of crop failure.</div>
          </>
        )}
      </div>
    );
  };

  const renderWhatIf = () => {
    const result = scenarioResult || {};
    const mlResponse = result.ml_support || {};
const mlPrediction = mlResponse.prediction || {};
const mlTopPredictions = mlPrediction.top_predictions || [];
const mlAvailable =
  mlResponse.success === true &&
  mlPrediction.model_status === "loaded";

    const scenarioClimate =
      result.scenario?.climate || {};

    const scenarioAnomaly =
      result.climate_anomaly ||
      result.anomaly ||
      {};

    const scenarioRisk =
  result.selected_crop_failure_risk ||
  result.risk ||
  {};

    const baselineCrop = extractCropName(
      result.baseline?.crop ||
        result.baseline_crop ||
        getBaselineCrop(),
      getBaselineCrop()
    );

    const baselineRisk = extractScore(
      result.baseline?.risk ??
        result.baseline_risk ??
        getBaselineRisk(),
      getBaselineRisk()
    );

    const simulatedCrop = extractCropName(
      result.best_crop ||
        result.crop_recommendation?.best_crop ||
        result.recommended_crop,
      baselineCrop
    );

    const simulatedSuitability =
      extractScore(
        result.best_crop?.suitability ??
          result.best_crop?.score ??
          result.crop_recommendation?.suitability ??
          result.crop_recommendation?.score,
        0
      );

    const simulatedRisk =
  extractScore(
    scenarioRisk.crop_failure_risk ??
      scenarioRisk.score ??
      result.best_crop?.failure_risk ??
      result.failure_risk ??
      result.risk_score,
    baselineRisk
  );

    const resilience = extractScore(
  scenarioRisk.crop_resilience ??
    result.crop_resilience ??
    result.best_crop?.resilience_score ??
    result.best_crop?.resilience,
  Math.max(0, 100 - simulatedRisk)
);

    const riskChange =
      result.risk_change !== undefined
        ? Number(result.risk_change)
        : simulatedRisk - baselineRisk;

    const baselineSuitability =
      extractScore(
        result.baseline?.suitability ??
          result.baseline_crop?.score ??
          result.baseline_crop?.suitability,
        0
      );

    const suitabilityChange =
      result.suitability_change !== undefined
        ? Number(result.suitability_change)
        : baselineSuitability > 0
        ? simulatedSuitability -
          baselineSuitability
        : 0;

    const dominantRisk =
      scenarioRisk.dominant_risk?.name ||
      scenarioRisk.dominant_risk ||
      result.dominant_risk?.name ||
      result.dominant_risk ||
      "Climate Variability";

    const dominantRiskScore =
      extractScore(
        scenarioRisk.dominant_risk?.score ??
          result.dominant_risk?.score ??
          scenarioRisk.dominant_score ??
          result.dominant_score,
        0
      );

    const signal =
      result.scenario_signal ||
      result.signal ||
      (riskChange >= 15
        ? "Risk increases significantly"
        : riskChange >= 5
        ? "Risk increases"
        : riskChange <= -5
        ? "Risk decreases"
        : "Risk remains broadly stable");

    const forecastRisk =
      result.forecast_risk ||
      scenarioRisk.forecast_risk ||
      {};

    const forecastValues =
      Array.isArray(
        result.forecast_series
      )
        ? result.forecast_series
        : Array.isArray(
            result.forecast_risk_values
          )
        ? result.forecast_risk_values
        : Array.isArray(
            forecastRisk.daily
          )
        ? forecastRisk.daily
        : [];

    const actions =
      Array.isArray(result.actions)
        ? result.actions
        : Array.isArray(
            scenarioRisk.actions
          )
        ? scenarioRisk.actions
        : [];

        const simulatedTemperature =
      firstFinite(
        result.scenario?.modified_temperature,
        scenarioClimate.temperature,
        result.scenario_temperature,
        firstFinite(climate.temperature) +
          Number(temperatureChange)
      );

    const simulatedRainfall =
      firstFinite(
        result.scenario?.modified_rainfall,
        scenarioClimate.rainfall,
        result.scenario_rainfall,
        firstFinite(climate.rainfall) *
          (1 + Number(rainfallChange) / 100)
      );

    const anomalyScore = firstFinite(
      scenarioAnomaly.score,
      result.anomaly_score
    );

    const rainfallSignal =
      firstFinite(
        scenarioAnomaly.rainfall_anomaly_percent,
        result.rainfall_anomaly_percent
      );
      const observedSevenDayRainfall = firstFinite(
  scenarioAnomaly.observed?.seven_day_rainfall,
  simulatedRainfall
);

const normalSevenDayRainfall = firstFinite(
  scenarioAnomaly.reference_normals?.normal_7day_rainfall,
  0
);

    const heatStress = firstFinite(
      scenarioAnomaly.stress_indicators
        ?.heat_stress?.score,
      result.heat_stress
    );

    const rainStress = firstFinite(
  scenarioAnomaly.stress_indicators
    ?.active_rainfall_stress?.score,
  scenarioAnomaly.stress_indicators
    ?.excess_rainfall?.score,
  result.rainfall_stress
);

    const forecastRows =
      Array.isArray(forecastValues)
        ? forecastValues
            .slice(0, 7)
            .map((item, index) => {
              if (
                typeof item ===
                "number"
              ) {
                return {
                  value: Number(item),
                  date: `Day ${
                    index + 1
                  }`
                };
              }

              const value =
                extractScore(
                  item,
                  0
                );

              return {
                value,
                date:
                  item?.date ||
                  item?.day ||
                  item?.time ||
                  `Day ${index + 1}`
              };
            })
        : [];

    return (
      <div className="page-content">
        <PageHeader
          eyebrow="CLIMATETWIN / WHAT-IF SIMULATOR"
          title="What-If Simulator"
          description="Change rainfall and temperature from the live baseline and let ClimateTwin recalculate climate stress, crop suitability, vulnerability, and agricultural risk."
          badge="LIVE OPEN-METEO"
        />

        <section className="whatif-intro-card">
          <div>
            <span className="eyebrow">
              CLIMATE SCENARIO SIMULATION
            </span>

            <h2>
              What Happens If Climate
              Variability Worsens?
            </h2>

            <p>
              Explore drought, heavy-rain,
              heatwave, and compound-extreme
              conditions before making an
              agricultural decision.
            </p>
          </div>

          <div className="whatif-live-baseline">
            <span>Live Baseline</span>

            <strong>
              {formatNumber(
                climate.temperature,
                1
              )}
              °C |{" "}
              {formatNumber(
                climate.rainfall,
                1
              )}
              mm rain
            </strong>
          </div>
        </section>

        <section className="simulation-controls">
          <div className="section-heading">
            <div>
              <span className="eyebrow">
                SIMULATION CONTROLS
              </span>

              <h2>Scenario Builder</h2>
            </div>
          </div>

          <div className="preset-grid">
            <ScenarioPreset
              active={
                scenarioPreset ===
                "baseline"
              }
              title="Baseline"
              subtitle="0% rain · 0°C"
              icon="◈"
              onClick={() =>
                applyScenarioPreset(
                  "baseline"
                )
              }
            />

            <ScenarioPreset
              active={
                scenarioPreset ===
                "drought"
              }
              title="Drought"
              subtitle="-50% rain · +2°C"
              icon="☀"
              onClick={() =>
                applyScenarioPreset(
                  "drought"
                )
              }
            />

            <ScenarioPreset
              active={
                scenarioPreset ===
                "heavyRain"
              }
              title="Heavy Rain"
              subtitle="+50% rain · +1°C"
              icon="☔"
              onClick={() =>
                applyScenarioPreset(
                  "heavyRain"
                )
              }
            />

            <ScenarioPreset
              active={
                scenarioPreset ===
                "heatwave"
              }
              title="Heatwave"
              subtitle="-20% rain · +5°C"
              icon="🔥"
              onClick={() =>
                applyScenarioPreset(
                  "heatwave"
                )
              }
            />

            <ScenarioPreset
              active={
                scenarioPreset ===
                "compound"
              }
              title="Compound Extreme"
              subtitle="+50% rain · +5°C"
              icon="⚠"
              onClick={() =>
                applyScenarioPreset(
                  "compound"
                )
              }
            />
          </div>

          <div className="slider-grid">
            <ScenarioSlider
              title="Rainfall change"
              value={rainfallChange}
              min={-50}
              max={50}
              step={5}
              suffix="%"
              minLabel="-50% (Drought)"
              midLabel="Baseline"
              maxLabel="+50% (Heavy Rain)"
              onChange={(value) => {
                setRainfallChange(
                  value
                );
                setScenarioPreset(
                  "custom"
                );
                setScenarioResult(null);
              }}
            />

            <ScenarioSlider
              title="Temperature change"
              value={temperatureChange}
              min={-5}
              max={5}
              step={1}
              suffix="°C"
              minLabel="-5°C (Cooler)"
              midLabel="Baseline"
              maxLabel="+5°C (Heatwave)"
              onChange={(value) => {
                setTemperatureChange(
                  value
                );
                setScenarioPreset(
                  "custom"
                );
                setScenarioResult(null);
              }}
            />
            <ScenarioSlider
  title="Additional rainfall"
  value={rainfallAdditionMm}
  min={0}
  max={100}
  step={5}
  suffix=" mm"
  minLabel="0 mm"
  midLabel="50 mm"
  maxLabel="100 mm"
  onChange={(value) => {
    setRainfallAdditionMm(value);
    setScenarioPreset("custom");
    setScenarioResult(null);
    setScenarioError("");
  }}
/>
          </div>

          <div className="scenario-baseline-grid">
            <div>
              <span>
                BASELINE CROP
              </span>

              <strong>
                {cropEmoji(
                  baselineCrop
                )}{" "}
                {baselineCrop}
              </strong>
            </div>

            <div>
              <span>
                BASELINE RISK
              </span>

              <strong>
                {formatNumber(
                  baselineRisk
                )}
                /100
              </strong>
            </div>

            <div>
              <span>
                ACTIVE SEASON
              </span>

              <strong>
                {getBaselineSeason()}
              </strong>
            </div>
          </div>

          <div className="simulation-buttons">
            <button
              className="primary-button"
              onClick={runScenario}
              disabled={
                scenarioLoading
              }
            >
              {scenarioLoading
                ? "Running Climate Simulation..."
                : "✦ Run Climate Simulation"}
            </button>

            <button
              className="secondary-button"
              onClick={resetScenario}
              disabled={
                scenarioLoading
              }
            >
              Reset to Baseline
            </button>
          </div>

          {scenarioError && (
            <Alert
              message={
                scenarioError
              }
            />
          )}
        </section>

        {scenarioResult && (
          <>
            <section className="simulation-outcome">
              <div className="section-heading">
                <div>
                  <span className="eyebrow">
                    SIMULATION OUTCOME
                  </span>

                  <h2>
                    ClimateTwin Decision
                    Engine
                  </h2>

                  <p>
                    Full ClimateTwin
                    decision engine under
                    the modified scenario.
                  </p>
                </div>
              </div>

              <div className="whatif-result-grid">
                <WhatIfResultCard
                  title="Simulated Top Crop"
                  value={`${cropEmoji(
                    simulatedCrop
                  )} ${simulatedCrop}`}
                  detail={`${formatNumber(
                    simulatedSuitability
                  )}/100`}
                />

                <WhatIfResultCard
                  title="Suitability Change"
                  value={`${
                    suitabilityChange >=
                    0
                      ? "+"
                      : ""
                  }${formatNumber(
                    suitabilityChange
                  )}`}
                  detail="vs baseline crop"
                  tone={
                    suitabilityChange >=
                    0
                      ? "good"
                      : "warning"
                  }
                />

                <WhatIfResultCard
                  title="Failure Risk"
                  value={`${formatNumber(
                    simulatedRisk
                  )}/100`}
                  detail={
                    scenarioRisk.level ||
                    riskLevel(
                      simulatedRisk
                    )
                  }
                  tone={riskTone(
                    simulatedRisk
                  )}
                />

                <WhatIfResultCard
                  title="Risk Change"
                  value={`${
                    riskChange >= 0
                      ? "+"
                      : ""
                  }${formatNumber(
                    riskChange
                  )}`}
                  detail="vs baseline"
                  tone={riskTone(
                    Math.abs(
                      riskChange
                    ) * 4
                  )}
                />

                <WhatIfResultCard
                  title="Resilience"
                  value={`${formatNumber(
                    resilience
                  )}/100`}
                  detail={
                    resilience >= 75
                      ? "Strong"
                      : resilience >= 50
                      ? "Moderate"
                      : "Weak"
                  }
                  tone={
                    resilience >= 75
                      ? "good"
                      : "warning"
                  }
                />

                <WhatIfResultCard
                  title="Dominant Risk"
                  value={dominantRisk}
                  detail={`${formatNumber(
                    dominantRiskScore
                  )}/100`}
                  tone={riskTone(
                    dominantRiskScore
                  )}
                />

                <WhatIfResultCard
                  title="Scenario Signal"
                  value={signal}
                  detail="Compared with baseline"
                />

                <WhatIfResultCard
                  title="Scenario Climate"
                  value={`${formatNumber(
                    simulatedTemperature,
                    1
                  )}°C`}
                  detail={`${formatNumber(
                    simulatedRainfall,
                    1
                  )} mm rainfall`}
                />
              </div>
                        </section>

            <section className="climate-impact-card">
              <div className="section-heading">
                <div>
                  <span className="eyebrow">
                    MACHINE LEARNING INSIGHTS
                  </span>
                  <h2>ML Crop Prediction</h2>
                  <p>
                    Independent crop prediction from the
                    Random Forest machine learning model.
                  </p>
                </div>
              </div>

              {mlAvailable ? (
                <>
                  <div className="whatif-result-grid">
                    <WhatIfResultCard
                      title="Predicted Crop"
                      value={`${cropEmoji(
                        mlPrediction.prediction
                      )} ${mlPrediction.prediction}`}
                      detail="Highest-ranked ML prediction"
                    />

                    <WhatIfResultCard
                      title="Model Confidence"
                      value={`${formatNumber(
                        mlPrediction.confidence
                      )}%`}
                      detail={
                        mlPrediction.confidence < 50
                          ? "Low confidence — treat as a suggestion"
                          : "Model prediction confidence"
                      }
                      tone={
                        mlPrediction.confidence < 50
                          ? "warning"
                          : "good"
                      }
                    />

                    <WhatIfResultCard
                      title="Model Status"
                      value="Loaded"
                      detail="Random Forest · 300 estimators"
                      tone="good"
                    />
                  </div>

                  <h3>Top 5 ML Crop Predictions</h3>

                  <div className="impact-grid">
                    {mlTopPredictions.map((item) => (
                      <ImpactMetric
                        key={item.crop}
                        title={item.crop}
                        value={`${formatNumber(
                          item.probability
                        )}%`}
                        label="Model probability"
                        tone="neutral"
                      />
                    ))}
                  </div>

                  <p>
                    These are model-generated suggestions,
                    not guaranteed crop recommendations.
                    Confirm suitability using local soil
                    testing and agricultural expertise.
                  </p>
                </>
              ) : (
                <p>
                  ML prediction is currently unavailable.
                  The climate decision engine results remain
                  available independently.
                </p>
              )}
            </section>

            <section className="climate-impact-card">
              <div className="section-heading">
                <div>
                  <span className="eyebrow">
                    CLIMATE IMPACT
                  </span>

                  <h2>
                    How the simulated
                    conditions changed the
                    climate signal
                  </h2>
                </div>
              </div>

              <div className="impact-grid">
                <ImpactMetric
                  title="Anomaly"
                  value={`${formatNumber(
                    anomalyScore
                  )}/100`}
                  label={
                    scenarioAnomaly.level ||
                    riskLevel(
                      anomalyScore
                    )
                  }
                  tone={riskTone(
                    anomalyScore
                  )}
                />

                <ImpactMetric
  title="Rainfall Signal"
  value={`${
    rainfallSignal >= 0 ? "+" : ""
  }${formatNumber(rainfallSignal)}%`}
  label={`${
    scenarioAnomaly.rainfall_status ||
    "Scenario rainfall signal"
  } · ${formatNumber(observedSevenDayRainfall)} mm observed vs ${formatNumber(normalSevenDayRainfall)} mm normal (7 days)`}
  tone={riskTone(
    Math.abs(rainfallSignal) / 2
  )}
/>
                <ImpactMetric
                  title="Heat Stress"
                  value={`${formatNumber(
                    heatStress
                  )}/100`}
                  label={riskLevel(
                    heatStress
                  )}
                  tone={riskTone(
                    heatStress
                  )}
                />

                <ImpactMetric
                  title="Rain Stress"
                  value={`${formatNumber(
                    rainStress
                  )}/100`}
                  label={riskLevel(
                    rainStress
                  )}
                  tone={riskTone(
                    rainStress
                  )}
                />
              </div>
            </section>

            <section className="forecast-risk-card">
              <div className="section-heading">
                <div>
                  <span className="eyebrow">
                    7-DAY SCENARIO RISK
                    OUTLOOK
                  </span>

                  <h2>
                    {result.risk_trend ||
                      forecastRisk.trend ||
                      "Stable"}{" "}
                    · average{" "}
                    {formatNumber(
                      forecastRisk.average ??
                        result.forecast_average ??
                        0
                    )}
                    /100 · peak{" "}
                    {formatNumber(
                      forecastRisk.peak ??
                        result.forecast_peak ??
                        0
                    )}
                    /100
                  </h2>
                </div>
              </div>

              {forecastRows.length >
              0 ? (
                <div className="scenario-forecast-table-wrap">
  <table className="scenario-forecast-table">
    <thead>
      <tr>
        <th>Forecast day</th>
        <th>Crop failure risk</th>
        <th>Risk level</th>
      </tr>
    </thead>

    <tbody>
      {forecastRows.map((item, index) => (
        <tr key={`${item.date}-${index}`}>
          <td>
            {(() => {
              const label = String(item.date ?? "").trim();

              const isISODate =
                /^\d{4}-\d{2}-\d{2}/.test(label);

              if (isISODate) {
                const parsed = new Date(
                  `${label.slice(0, 10)}T00:00:00`
                );

                if (!Number.isNaN(parsed.getTime())) {
                  return parsed.toLocaleDateString("en-IN", {
                    day: "2-digit",
                    month: "short"
                  });
                }
              }

              return /^\d+$/.test(label)
                ? `Day ${label}`
                : label || `Day ${index + 1}`;
            })()}
          </td>

          <td>
            <strong>{formatNumber(item.value)}/100</strong>
          </td>

          <td>
            <span className={`risk-level ${riskTone(item.value)}`}>
              {riskLevel(item.value)}
            </span>
          </td>
        </tr>
      ))}
    </tbody>
  </table>
</div>
              ) : (
                <div className="empty-card">
                  Forecast risk values are not
                  available for this scenario.
                </div>
              )}

              <div className="forecast-summary">
                <span>
                  Lowest:{" "}
                  <strong>
                    {formatNumber(
                      forecastValues.length > 0
                        ? Math.min(
                            ...forecastValues
                              .slice(0, 7)
                              .map((item) =>
                                firstFinite(
                                  typeof item === "number"
                                    ? item
                                    : item?.value,
                                  typeof item === "number"
                                    ? item
                                    : item?.risk,
                                  extractScore(item, 0)
                                )
                              )
                          )
                        : firstFinite(
                            forecastRisk.lowest,
                            result.forecast_lowest,
                            0
                          )
                    )}
                    /100
                  </strong>
                </span>

                <span>
                  Peak:{" "}
                  <strong>
                    {formatNumber(
                      forecastRisk.peak ??
                        result.forecast_peak ??
                        0
                    )}
                    /100
                  </strong>

                  {forecastRisk.peak_date
                    ? ` on ${forecastRisk.peak_date}`
                    : ""}
                </span>
              </div>
            </section>

            <section className="recommended-response">
              <div className="section-heading">
                <div>
                  <span className="eyebrow">
                    RECOMMENDED RESPONSE
                  </span>

                  <h2>
                    Actions generated from
                    the simulated risk profile
                  </h2>
                </div>
              </div>

              <div className="response-grid">
                {actions.length > 0 ? (
                  actions
                    .slice(0, 5)
                    .map(
                      (
                        action,
                        index
                      ) => (
                        <div
                          className="response-action"
                          key={index}
                        >
                          <span>
                            {String(
                              index +
                                1
                            ).padStart(
                              2,
                              "0"
                            )}
                          </span>

                          <p>
                            {safeText(
                              action
                            )}
                          </p>
                        </div>
                      )
                    )
                ) : (
                  <>
                    <div className="response-action">
                      <span>01</span>

                      <p>
                        Continue monitoring
                        climate, soil
                        moisture, and crop
                        conditions.
                      </p>
                    </div>

                    <div className="response-action">
                      <span>02</span>

                      <p>
                        Compare the scenario
                        against the baseline
                        before making a crop
                        or irrigation
                        decision.
                      </p>
                    </div>
                  </>
                )}
              </div>
            </section>

            <div className="risk-disclaimer">
              Decision-support note: What-If results
              are scenario estimates derived from the
              selected climate perturbations and
              available farm inputs. They are not
              forecasts or calibrated probabilities of
              crop failure.
            </div>
          </>
        )}
      </div>
    );
  };

  const renderAssistant = () => {
    return (
      <div className="page-content">
        <PageHeader
          eyebrow="CLIMATETWIN / AI FARMER ASSISTANT"
          title="AI Farmer Assistant"
          description="Ask agriculture questions using the current farm, climate, soil, and risk context."
        />

        <section className="assistant-card">
          <div className="assistant-intro">
            <div className="assistant-icon">
              ✦
            </div>

            <div>
              <span className="eyebrow">
                CONTEXT-AWARE AGRICULTURAL AI
              </span>

              <h2>Ask ClimateTwin</h2>

              <p>
                The assistant can explain crop
                recommendations, climate risks,
                irrigation concerns, soil
                conditions, and farm decisions.
              </p>
            </div>
          </div>

          <div className="assistant-context">
            <span>
              Location:{" "}
              <strong>{location}</strong>
            </span>

            <span>
              Crop:{" "}
              <strong>
                {getBaselineCrop()}
              </strong>
            </span>

            <span>
              Temperature:{" "}
              <strong>
                {formatNumber(
                  climate.temperature,
                  1
                )}°C
              </strong>
            </span>

            <span>
              Soil pH:{" "}
              <strong>
                {formatNumber(
                  soil.ph,
                  1
                )}
              </strong>
            </span>
          </div>

          <div className="assistant-input-row">
            <textarea
              value={assistantQuestion}
              onChange={(event) =>
                setAssistantQuestion(
                  event.target.value
                )
              }
              placeholder="Example: Why is this crop recommended for my farm?"
              rows={4}
            />

            <button
              className="primary-button"
              onClick={askAssistant}
              disabled={
                assistantLoading ||
                !assistantQuestion.trim()
              }
            >
              {assistantLoading
                ? "Thinking..."
                : "Ask AI ✦"}
            </button>
          </div>

          {assistantAnswer && (
            <div className="assistant-answer">
              <span className="eyebrow">
                AI RESPONSE
              </span>

              <div>
                {safeText(
                  assistantAnswer
                )}
              </div>
            </div>
          )}
        </section>

        <section className="plant-doctor-card">
          <div className="section-heading">
            <div>
              <span className="eyebrow">
                PLANT DOCTOR
              </span>

              <h2>AI Plant Image Analysis</h2>

              <p>
                Upload a plant image to identify
                visible crop condition, possible
                concerns, and recommended first
                actions.
              </p>
            </div>
          </div>

          <div className="plant-doctor-grid">
            <div className="plant-upload">
              <input
                type="file"
                accept="image/*"
                onChange={
                  handlePlantImage
                }
              />

              {plantPreview ? (
                <img
                  src={plantPreview}
                  alt="Plant preview"
                  className="plant-preview"
                />
              ) : (
                <div className="plant-placeholder">
                  Upload a plant image
                </div>
              )}

              <button
                className="primary-button"
                onClick={scanPlant}
                disabled={
                  plantLoading ||
                  !plantImage
                }
              >
                {plantLoading
                  ? "Analyzing Plant..."
                  : "Analyze Plant"}
              </button>

              {plantError && (
                <Alert
                  message={
                    plantError
                  }
                />
              )}
            </div>

            <div className="plant-result">
              {plantResult ? (
                <>
                  <span className="eyebrow">
                    AI PLANT REPORT
                  </span>

                  <h3>
                    {safeText(
                      plantResult.plant ||
                        plantResult.crop ||
                        plantResult.plant_name,
                      "Plant Analysis"
                    )}
                  </h3>

                  <div className="plant-result-grid">
                    <InfoCard
                      title="Condition"
                      icon="◉"
                      value={safeText(
                        plantResult.condition ||
                          plantResult.health,
                        "Analysis available"
                      )}
                      description=""
                    />

                    <InfoCard
                      title="Confidence"
                      icon="✦"
                      value={safeText(
                        plantResult.confidence ||
                          plantResult.confidence_score,
                        "Not specified"
                      )}
                      description=""
                    />
                  </div>

                  <div className="plant-report-text">
                    {safeText(
                      plantResult.summary ||
                        plantResult.analysis ||
                        plantResult.description ||
                        plantResult.response,
                      "Plant analysis completed."
                    )}
                  </div>
                </>
              ) : (
                <div className="empty-card">
                  Your AI plant diagnosis will
                  appear here after scanning.
                </div>
              )}
            </div>
          </div>
        </section>
      </div>
    );
  };


  const renderPage = () => {
    if (page === "dashboard") {
      return renderDashboard();
    }

    if (page === "climate") {
      return renderClimate();
    }

    if (page === "crop") {
      return renderCropAdvisor();
    }

    if (page === "risk") {
      return renderRisk();
    }

    if (page === "whatif") {
      return renderWhatIf();
    }

    if (page === "assistant") {
      return renderAssistant();
    }

    if (page === "farm") {
      return (
        <FarmProfilePage
          farms={farms}
          activeFarm={activeFarm}
          onSaveFarm={saveFarm}
          onDeleteFarm={deleteFarm}
          onApplyToSession={applyFarmToSession}
          indianStates={INDIAN_STATES}
          loading={farmLoading}
          message={farmMessage}
        />
      );
    }

    if (page === "history") {
      return (
        <HistoricalRiskPage
          records={historyRecords}
          summary={historySummary}
          activeFarm={activeFarm}
          farms={farms}
          selectedFarmFilter={selectedFarmFilter}
          onSelectFarmFilter={handleHistoryFarmFilter}
          onRecordAssessment={recordCurrentAssessment}
          onRefresh={() => loadHistory()}
          loading={historyLoading}
          message={historyMessage}
        />
      );
    }


    return renderDashboard();
  };


  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">
            ✦
          </div>

          <div>
            <strong>
              ClimateTwin
            </strong>

            <span>
              AI AGRICULTURE INTELLIGENCE
            </span>
          </div>
        </div>

        <div className="workspace-label">
          WORKSPACE
        </div>

        <nav className="sidebar-nav">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              className={`nav-item ${
                page === item.id
                  ? "active"
                  : ""
              }`}
              onClick={() =>
                setPage(item.id)
              }
            >
              <span className="nav-icon">
                {item.icon}
              </span>

              <span>
                {item.label}
              </span>
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="system-status">
            <span className="status-dot" />

            <div>
              <strong>
                SYSTEM ONLINE
              </strong>

              <span>
                Live Weather & ML Anomaly
                Engine
              </span>
            </div>
          </div>

          <div className="version-label">
            ClimateTwin AI v3.2
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="location-control">
            <span className="topbar-label">
              AGRICULTURAL ZONE
            </span>

            <select
              value={location}
              onChange={(event) =>
                setLocation(
                  event.target.value
                )
              }
            >
              {INDIAN_STATES.map(
                (state) => (
                  <option
                    key={state}
                    value={state}
                  >
                    {state}
                  </option>
                )
              )}
            </select>
          </div>

          <div className="topbar-actions">
            {lastUpdated && (
              <span className="last-updated">
                Updated{" "}
                {lastUpdated.toLocaleTimeString(
                  "en-IN",
                  {
                    hour: "2-digit",
                    minute: "2-digit"
                  }
                )}
              </span>
            )}

            <button
              className="refresh-button"
              onClick={() =>
                loadLocationData(
                  location
                )
              }
              disabled={
                weatherLoading
              }
            >
              ↻
            </button>
          </div>
        </header>

        {weatherLoading && (
          <div className="loading-strip">
            Fetching live climate
            intelligence...
          </div>
        )}

        {renderPage()}
      </main>
    </div>
  );
}

function PageHeader({
  eyebrow,
  title,
  description,
  badge
}) {
  return (
    <div className="page-header">
      <div>
        <span className="eyebrow">
          {eyebrow}
        </span>

        <div className="page-title-row">
          <h1>{title}</h1>

          {badge && (
            <span className="page-badge">
              {badge}
            </span>
          )}
        </div>

        <p>{description}</p>
      </div>
    </div>
  );
}

function MetricCard({
  title,
  value,
  label,
  tone = "good",
  icon
}) {
  return (
    <div className="metric-card">
      <div className="metric-card-head">
        <span className="metric-icon">
          {icon}
        </span>

        <span>{title}</span>
      </div>

      <strong>{safeText(value)}</strong>

      <span
        className={`metric-label ${tone}`}
      >
        {safeText(label)}
      </span>
    </div>
  );
}

function InfoCard({
  title,
  value,
  description,
  icon
}) {
  return (
    <div className="info-card">
      <div className="info-card-icon">
        {icon}
      </div>

      <div>
        <span className="eyebrow">
          {title}
        </span>

        <h3>
          {safeText(value)}
        </h3>

        {description && (
          <p>
            {safeText(
              description
            )}
          </p>
        )}
      </div>
    </div>
  );
}

function RiskBar({
  title,
  score,
  weight
}) {
  const value =
    Number(score) || 0;

  return (
    <div className="risk-bar-card">
      <div className="risk-bar-head">
        <div>
          <strong>
            {title}
          </strong>

          <span>
            Weight {weight}
          </span>
        </div>

        <strong>
          {formatNumber(value)}%
        </strong>
      </div>

      <div className="progress-track">
        <div
          className={`progress-fill ${riskTone(
            value
          )}`}
          style={{
            width: `${clamp(
              value
            )}%`
          }}
        />
      </div>
    </div>
  );
}

function RiskHighlight({
  icon,
  title,
  value,
  detail
}) {
  return (
    <div className="risk-highlight">
      <div className="risk-highlight-icon">
        {icon}
      </div>

      <span>{title}</span>

      <strong>
        {safeText(value)}
      </strong>

      <small>
        {safeText(detail)}
      </small>
    </div>
  );
}

function ScenarioPreset({
  title,
  subtitle,
  icon,
  active,
  onClick
}) {
  return (
    <button
      className={`scenario-preset ${
        active ? "active" : ""
      }`}
      onClick={onClick}
    >
      <span className="scenario-preset-icon">
        {icon}
      </span>

      <span className="scenario-preset-content">
        <strong>{title}</strong>
        <small>{subtitle}</small>
      </span>
    </button>
  );
}

function ScenarioSlider({
  title,
  value,
  min,
  max,
  step,
  suffix,
  minLabel,
  midLabel,
  maxLabel,
  onChange
}) {
  const percentage =
    ((Number(value) -
      Number(min)) /
      (Number(max) -
        Number(min))) *
    100;

  return (
    <div className="scenario-slider">
      <div className="scenario-slider-head">
        <strong>{title}</strong>

        <span>
          {value > 0 ? "+" : ""}
          {value}
          {suffix}
        </span>
      </div>

      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(event) =>
          onChange(
            Number(
              event.target.value
            )
          )
        }
        style={{
          "--slider-progress": `${percentage}%`
        }}
      />

      <div className="slider-labels">
        <span>{minLabel}</span>
        <span>{midLabel}</span>
        <span>{maxLabel}</span>
      </div>
    </div>
  );
}

function WhatIfResultCard({
  title,
  value,
  detail,
  tone
}) {
  return (
    <div className="whatif-result-card">
      <span>{title}</span>

      <strong>
        {safeText(value)}
      </strong>

      <small
        className={tone || ""}
      >
        {safeText(detail)}
      </small>
    </div>
  );
}

function ImpactMetric({
  title,
  value,
  label,
  tone
}) {
  return (
    <div className="impact-metric">
      <span>{title}</span>

      <strong>
        {safeText(value)}
      </strong>

      <small className={tone}>
        {safeText(label)}
      </small>
    </div>
  );
}

function Alert({ message }) {
  return (
    <div className="alert">
      <span>!</span>

      <p>
        {safeText(message)}
      </p>
    </div>
  );
}

export default App;
