import { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

const PRESET_REGIONS = [
  { name: "Maharashtra (Central)", lat: 19.7515, lon: 75.7139 },
  { name: "Punjab (North)", lat: 31.1471, lon: 75.3412 },
  { name: "Karnataka (South)", lat: 15.3173, lon: 75.7139 },
  { name: "Gujarat (West)", lat: 22.2587, lon: 71.1924 },
  { name: "Uttar Pradesh (Gangetic)", lat: 26.8467, lon: 80.9462 },
  { name: "Tamil Nadu (South-East)", lat: 11.1271, lon: 78.6569 }
];

export default function FarmMapPicker({ latitude, longitude, onLocationSelect }) {
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const markerRef = useRef(null);

  const latNum = Number(latitude) || 19.7515;
  const lonNum = Number(longitude) || 75.7139;

  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (!mapInstanceRef.current) {
      const map = L.map(mapContainerRef.current, {
        zoomControl: true,
        scrollWheelZoom: true
      }).setView([latNum, lonNum], 7);

      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
        maxZoom: 18
      }).addTo(map);

      // Custom marker icon without Vite asset resolution issues
      const customPin = L.divIcon({
        className: "custom-map-pin",
        html: `<div style="background:#10b981;width:28px;height:28px;border-radius:50%;border:3px solid #ffffff;box-shadow:0 0 16px rgba(16,185,129,0.8);display:flex;align-items:center;justify-content:center;font-size:14px;cursor:grab;">🌱</div>`,
        iconSize: [28, 28],
        iconAnchor: [14, 14]
      });

      const marker = L.marker([latNum, lonNum], {
        icon: customPin,
        draggable: true
      }).addTo(map);

      marker.on("dragend", (e) => {
        const pos = e.target.getLatLng();
        onLocationSelect(
          Number(pos.lat.toFixed(4)),
          Number(pos.lng.toFixed(4))
        );
      });

      map.on("click", (e) => {
        marker.setLatLng(e.latlng);
        onLocationSelect(
          Number(e.latlng.lat.toFixed(4)),
          Number(e.latlng.lng.toFixed(4))
        );
      });

      mapInstanceRef.current = map;
      markerRef.current = marker;

      // Delayed resize to ensure container has finished rendering
      setTimeout(() => {
        if (mapInstanceRef.current) {
          mapInstanceRef.current.invalidateSize();
        }
      }, 250);
    } else {
      mapInstanceRef.current.setView([latNum, lonNum], mapInstanceRef.current.getZoom());
      if (markerRef.current) {
        markerRef.current.setLatLng([latNum, lonNum]);
      }
    }

    return () => {
      // Map cleanup on unmount
      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove();
        mapInstanceRef.current = null;
        markerRef.current = null;
      }
    };
  }, [latNum, lonNum, onLocationSelect]);

  const handlePresetSelect = (pLat, pLon) => {
    if (mapInstanceRef.current && markerRef.current) {
      mapInstanceRef.current.setView([pLat, pLon], 8);
      markerRef.current.setLatLng([pLat, pLon]);
    }
    onLocationSelect(pLat, pLon);
  };

  return (
    <div className="farm-map-wrapper">
      <div className="farm-map-header">
        <div className="farm-map-title">
          <span className="eyebrow">INTERACTIVE LEAFLET MAP</span>
          <p>Click anywhere or drag marker to select precise farm coordinates</p>
        </div>
        <div className="coords-badge">
          <span>Lat: <strong>{latNum.toFixed(4)}°</strong></span>
          <span className="divider">·</span>
          <span>Lon: <strong>{lonNum.toFixed(4)}°</strong></span>
        </div>
      </div>

      <div
        ref={mapContainerRef}
        className="leaflet-map-canvas"
        style={{
          width: "100%",
          height: "360px",
          borderRadius: "12px",
          border: "1px solid rgba(255, 255, 255, 0.12)",
          overflow: "hidden"
        }}
      />

      <div className="map-presets-strip">
        <span className="preset-label">Quick Regions:</span>
        <div className="preset-pill-group">
          {PRESET_REGIONS.map((region) => (
            <button
              key={region.name}
              type="button"
              className="preset-pill"
              onClick={() => handlePresetSelect(region.lat, region.lon)}
            >
              {region.name}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
