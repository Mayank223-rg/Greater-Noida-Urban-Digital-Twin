
import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";

const API_BASE = "http://127.0.0.1:8000";

const COLORS = {
  low: "#16a34a",
  moderate: "#eab308",
  high: "#dc2626",
  no_traffic: "#94a3b8",
  unknown: "#64748b",
};

const EMPTY_STATS = {
  total: 0,
  low: 0,
  moderate: 0,
  high: 0,
  noTraffic: 0,
  unknown: 0,
};

export default function TrafficMap() {
  const mapRef = useRef(null);
  const mapInstance = useRef(null);
  const roadLayer = useRef(null);
  const pollutionLayer = useRef(null);

  const [hour, setHour] = useState(8);
  const [area, setArea] = useState("All Areas");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [stats, setStats] = useState(EMPTY_STATS);
  const [dailyData, setDailyData] = useState([]);
  const [playing, setPlaying] = useState(false);
  const [showPollution, setShowPollution] = useState(true);
  const [pollutionHorizon, setPollutionHorizon] = useState(1);

  // Initialize Leaflet map
  useEffect(() => {
    const map = L.map(mapRef.current).setView(
      [28.51, 77.5],
      12
    );

    L.tileLayer(
      "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
      {
        attribution: "&copy; OpenStreetMap contributors",
        maxZoom: 19,
      }
    ).addTo(map);

    mapInstance.current = map;

    return () => {
      map.remove();
      mapInstance.current = null;
      roadLayer.current = null;
      pollutionLayer.current = null;
    };
  }, []);

  // Fetch current-hour traffic and update map
  useEffect(() => {
    if (!mapInstance.current) return;

    let cancelled = false;

    async function loadTraffic() {
      setLoading(true);
      setError("");

      try {
        const areaParam =
          area === "All Areas"
            ? ""
            : `&area=${encodeURIComponent(area)}`;

        const response = await fetch(
          `${API_BASE}/api/map/traffic?hour=${hour}${areaParam}`
        );

        if (!response.ok) {
          throw new Error("Unable to load traffic data");
        }

        const data = await response.json();

        if (cancelled) return;

        const features = data.features || [];

        const newStats = {
          total: features.length,
          low: 0,
          moderate: 0,
          high: 0,
          noTraffic: 0,
          unknown: 0,
        };

        features.forEach((feature) => {
          const intensity =
            feature.properties.traffic_intensity;

          if (intensity === "low") newStats.low++;
          else if (intensity === "moderate") newStats.moderate++;
          else if (intensity === "high") newStats.high++;
          else if (intensity === "no_traffic") newStats.noTraffic++;
          else newStats.unknown++;
        });

        setStats(newStats);

        if (roadLayer.current) {
          mapInstance.current.removeLayer(roadLayer.current);
          roadLayer.current = null;
        }

        roadLayer.current = L.geoJSON(data, {
          style: (feature) => {
            const intensity =
              feature.properties.traffic_intensity || "unknown";

            return {
              color: COLORS[intensity] || COLORS.unknown,
              weight:
                intensity === "high" ? 4 :
                intensity === "moderate" ? 3 :
                2,
              opacity: 0.95,
            };
          },

          onEachFeature: (feature, layer) => {
            const p = feature.properties;

            const labels = {
              low: "Low traffic",
              moderate: "Moderate traffic",
              high: "High traffic",
              no_traffic: "No traffic recorded",
              unknown: "Unknown",
            };

            const intensity =
              p.traffic_intensity || "unknown";

            layer.bindPopup(`
              <b>${p.area_name || "Road"}</b><br/>
              Road ID: ${p.road_edge_id}<br/>
              Traffic intensity: <b>${labels[intensity]}</b><br/>
              Speed: ${p.speed_kmh ?? "N/A"} km/h<br/>
              Density: ${p.density ?? "N/A"}<br/>
              Flow: ${p.flow ?? "N/A"}<br/>
              Hour: ${p.hour}:00
            `);
          },
        }).addTo(mapInstance.current);

        // Render pollution as a separate Leaflet overlay. Sensor coordinates
        // are not verified; use representative centres of the mapped study areas.
        if (pollutionLayer.current) {
          mapInstance.current.removeLayer(pollutionLayer.current);
          pollutionLayer.current = null;
        }

        if (showPollution) {
          try {
            const [stationResponse, forecastResponse] = await Promise.all([
              fetch(`${API_BASE}/api/pollution/stations`),
              fetch(`${API_BASE}/api/pollution/forecast`),
            ]);
            if (stationResponse.ok && forecastResponse.ok && !cancelled) {
              const [stationData, forecastData] = await Promise.all([
                stationResponse.json(),
                forecastResponse.json(),
              ]);
              const stationAreaNames = {
                site_1541: "Knowledge Park III",
                site_5121: "Knowledge Park V",
              };

              const collectCoords = (coords, result) => {
                if (!Array.isArray(coords)) return;
                if (coords.length >= 2 &&
                    typeof coords[0] === "number" &&
                    typeof coords[1] === "number") {
                  result.push(coords);
                  return;
                }
                coords.forEach((item) => collectCoords(item, result));
              };

              const areaPoints = {};
              features.forEach((feature) => {
                const name = feature.properties?.area_name;
                if (!name) return;
                const points = areaPoints[name] || [];
                collectCoords(feature.geometry?.coordinates, points);
                areaPoints[name] = points;
              });

              const pm25Band = (value) => {
                if (value == null || !Number.isFinite(Number(value))) {
                  return { color: "#64748b", label: "Unavailable" };
                }
                const v = Number(value);
                if (v <= 30) return { color: "#16a34a", label: "Good (0–30)" };
                if (v <= 60) return { color: "#84cc16", label: "Satisfactory (31–60)" };
                if (v <= 90) return { color: "#eab308", label: "Moderate (61–90)" };
                if (v <= 120) return { color: "#f97316", label: "Poor (91–120)" };
                if (v <= 250) return { color: "#dc2626", label: "Very poor (121–250)" };
                return { color: "#7f1d1d", label: "Severe (>250)" };
              };

              const markers = [];
              (stationData.stations || []).forEach((station) => {
                const areaName = stationAreaNames[station.station_id];
                const coords = areaPoints[areaName] || [];
                if (!areaName || !coords.length) return;

                const lon = coords.reduce((sum, point) => sum + point[0], 0) / coords.length;
                const lat = coords.reduce((sum, point) => sum + point[1], 0) / coords.length;
                const readings = station.latest_readings || {};
                const forecastRecord = (forecastData.stations || []).find(
                  (item) => item.station_id === station.station_id
                );
                const horizonKey = `${pollutionHorizon}_hour`;
                const selectedForecast = forecastRecord?.forecasts_by_horizon?.[horizonKey]?.forecasts || {};
                const forecastPm25 = selectedForecast["PM2.5"];
                const forecastPm10 = selectedForecast.PM10;
                const band = pm25Band(forecastPm25);

                const marker = L.circleMarker([lat, lon], {
                  radius: 12,
                  color: "#f8fafc",
                  weight: 2,
                  fillColor: band.color,
                  fillOpacity: 0.95,
                });

                marker.bindTooltip(`${areaName} · +${pollutionHorizon}h forecast`, { direction: "top" });
                marker.bindPopup(`
                  <div style="min-width:210px">
                    <b>${areaName}</b><br/>
                    <hr style="margin:6px 0"/>
                    <b>Forecast (+${pollutionHorizon} hour)</b><br/>
                    <b>PM2.5:</b> ${forecastPm25 != null ? Number(forecastPm25).toFixed(1) : "N/A"} µg/m³<br/>
                    <b>PM10:</b> ${forecastPm10 != null ? Number(forecastPm10).toFixed(1) : "N/A"} µg/m³<br/>
                    <b>PM2.5 band:</b> ${band.label}<br/>
                    <hr style="margin:6px 0"/>
                    <b>Latest observation</b><br/>
                    PM2.5: ${readings["PM2.5"] ?? "N/A"} µg/m³<br/>
                    PM10: ${readings.PM10 ?? "N/A"} µg/m³<br/>
                    NO₂: ${readings.NO2 ?? "N/A"}<br/>
                    SO₂: ${readings.SO2 ?? "N/A"}<br/>
                    <small>Observed: ${station.period_start ?? "N/A"}</small><br/>
                    <small>Approximate study-area centre, not an exact sensor location.</small><br/>
                    <small>Forecast is a recursive model estimate, not an official AQI reading.</small>
                  </div>
                `);
                markers.push(marker);
              });

              pollutionLayer.current = L.layerGroup(markers).addTo(mapInstance.current);
            }
          } catch (pollutionError) {
            console.warn("Pollution overlay could not be loaded:", pollutionError);
          }
        }

        const bounds = roadLayer.current.getBounds();

        if (bounds.isValid()) {
          mapInstance.current.flyToBounds(bounds, {
            padding: [60, 60],
            maxZoom: area === "All Areas" ? 12 : 17,
            duration: 1.2,
          });
        }

      } catch (err) {
        if (!cancelled) {
          console.error("Traffic map error:", err);
          setError(err.message);
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    loadTraffic();

    return () => {
      cancelled = true;
    };
  }, [hour, area, showPollution, pollutionHorizon]);

  // Fetch 24-hour traffic analysis
  useEffect(() => {
    let cancelled = false;

    async function loadDailySummary() {
      try {
        const areaParam =
          area === "All Areas"
            ? ""
            : `?area=${encodeURIComponent(area)}`;

        const response = await fetch(
          `${API_BASE}/api/map/traffic/daily-summary${areaParam}`
        );

        if (!response.ok) {
          throw new Error("Unable to load daily traffic analysis");
        }

        const data = await response.json();

        if (!cancelled) {
          setDailyData(data.hours || []);
        }

      } catch (err) {
        if (!cancelled) {
          console.error("Daily analysis error:", err);
          setError(err.message);
        }
      }
    }

    loadDailySummary();

    return () => {
      cancelled = true;
    };
  }, [area]);

  // Automatic hour-by-hour playback
  useEffect(() => {
    if (!playing) return;

    const timer = setInterval(() => {
      setHour((previous) => {
        if (previous >= 23) {
          setPlaying(false);
          return 23;
        }

        return previous + 1;
      });
    }, 1500);

    return () => clearInterval(timer);
  }, [playing]);

  // Find peak high-density traffic hour
  const peakHour = dailyData.length
    ? dailyData.reduce((peak, current) =>
        current.high > peak.high ? current : peak
      )
    : null;

  // Find hour with most active roads
  const busiestHour = dailyData.length
    ? dailyData.reduce((peak, current) =>
        current.active_roads > peak.active_roads
          ? current
          : peak
      )
    : null;

  const statCards = [
    { label: "Total Roads", value: stats.total, color: "#38bdf8" },
    { label: "Low Traffic", value: stats.low, color: COLORS.low },
    { label: "Moderate Traffic", value: stats.moderate, color: COLORS.moderate },
    { label: "High Traffic", value: stats.high, color: COLORS.high },
    { label: "No Traffic", value: stats.noTraffic, color: COLORS.no_traffic },
    { label: "Unknown", value: stats.unknown, color: COLORS.unknown },
  ];

  return (
    <div style={{ width: "100%" }}>

      {/* Current Traffic Statistics */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(135px, 1fr))",
          gap: "12px",
          marginBottom: "20px",
        }}
      >
        {statCards.map((card) => (
          <div
            key={card.label}
            style={{
              background: "#111d2e",
              border: "1px solid #26364a",
              borderRadius: "10px",
              padding: "15px",
              borderTop: `3px solid ${card.color}`,
            }}
          >
            <div style={{ fontSize: "12px", color: "#9ca3af" }}>
              {card.label}
            </div>

            <div
              style={{
                fontSize: "25px",
                fontWeight: "700",
                color: card.color,
                marginTop: "8px",
              }}
            >
              {card.value.toLocaleString("en-IN")}
            </div>
          </div>
        ))}
      </div>

      {/* Daily Analysis Highlights */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
          gap: "12px",
          marginBottom: "20px",
        }}
      >
        <div style={highlightStyle}>
          <div style={smallLabel}>Peak high-density hour</div>
          <div style={highlightValue}>
            {peakHour
              ? `${String(peakHour.hour).padStart(2, "0")}:00`
              : "--"}
          </div>
          <div style={smallLabel}>
            {peakHour ? `${peakHour.high} high-density roads` : "Loading..."}
          </div>
        </div>

        <div style={highlightStyle}>
          <div style={smallLabel}>Highest active-road count</div>
          <div style={highlightValue}>
            {busiestHour
              ? `${String(busiestHour.hour).padStart(2, "0")}:00`
              : "--"}
          </div>
          <div style={smallLabel}>
            {busiestHour
              ? `${busiestHour.active_roads} active roads`
              : "Loading..."}
          </div>
        </div>
      </div>

      {/* 24-Hour Traffic Chart */}
      <div style={panelStyle}>
        <h3 style={{ marginTop: 0 }}>24-Hour Traffic Analysis</h3>

        <p style={smallLabel}>
          Select a bar to display traffic conditions for that hour.
        </p>

        <div style={{ width: "100%", height: 320 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={dailyData}
              margin={{ top: 15, right: 15, left: 0, bottom: 5 }}
              onClick={(event) => {
                if (event?.activePayload?.[0]?.payload) {
                  setPlaying(false);
                  setHour(event.activePayload[0].payload.hour);
                }
              }}
            >
              <CartesianGrid
                strokeDasharray="3 3"
                stroke="#334155"
              />

              <XAxis
                dataKey="hour"
                tickFormatter={(value) =>
                  `${String(value).padStart(2, "0")}:00`
                }
                stroke="#94a3b8"
                fontSize={11}
              />

              <YAxis stroke="#94a3b8" fontSize={11} />

              <Tooltip
                contentStyle={{
                  background: "#111d2e",
                  border: "1px solid #334155",
                  borderRadius: "8px",
                  color: "#fff",
                }}
                labelFormatter={(value) =>
                  `Hour: ${String(value).padStart(2, "0")}:00`
                }
              />

              <Legend />

              <Bar
                dataKey="low"
                name="Low"
                stackId="traffic"
                fill={COLORS.low}
              />

              <Bar
                dataKey="moderate"
                name="Moderate"
                stackId="traffic"
                fill={COLORS.moderate}
              />

              <Bar
                dataKey="high"
                name="High"
                stackId="traffic"
                fill={COLORS.high}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Playback Controls */}
      <div style={{ ...panelStyle, marginTop: "16px" }}>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            flexWrap: "wrap",
            gap: "12px",
          }}
        >
          <h3 style={{ margin: 0 }}>Traffic Playback</h3>

          <span style={{ color: "#38bdf8", fontWeight: "700" }}>
            {String(hour).padStart(2, "0")}:00
          </span>
        </div>

        <div
          style={{
            display: "flex",
            gap: "10px",
            flexWrap: "wrap",
            marginTop: "16px",
          }}
        >
          <button
            onClick={() => {
              if (hour >= 23) setHour(0);
              setPlaying(!playing);
            }}
            style={buttonStyle}
          >
            {playing ? "Pause" : "Play"}
          </button>

          <button
            onClick={() => {
              setPlaying(false);
              setHour(0);
            }}
            style={buttonStyle}
          >
            Reset
          </button>

          <button
            onClick={() => {
              setPlaying(false);
              setHour((previous) => Math.max(0, previous - 1));
            }}
            disabled={hour === 0}
            style={buttonStyle}
          >
            Previous hour
          </button>

          <button
            onClick={() => {
              setPlaying(false);
              setHour((previous) => Math.min(23, previous + 1));
            }}
            disabled={hour === 23}
            style={buttonStyle}
          >
            Next hour
          </button>
        </div>

        <input
          type="range"
          min="0"
          max="23"
          value={hour}
          onChange={(e) => {
            setPlaying(false);
            setHour(Number(e.target.value));
          }}
          style={{
            width: "100%",
            marginTop: "20px",
            accentColor: "#38bdf8",
          }}
        />

        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            color: "#94a3b8",
            fontSize: "12px",
          }}
        >
          <span>00:00</span>
          <span>06:00</span>
          <span>12:00</span>
          <span>18:00</span>
          <span>23:00</span>
        </div>

        <p style={smallLabel}>
          Playback advances one simulated hour every 1.5 seconds.
          It stops at 23:00.
        </p>
      </div>

      {/* Map Controls */}
      <div style={{ ...panelStyle, marginTop: "16px" }}>
        <div
          style={{
            display: "flex",
            gap: "15px",
            flexWrap: "wrap",
            alignItems: "center",
          }}
        >
          <label>
            Hour:{" "}
            <select
              value={hour}
              onChange={(e) => {
                setPlaying(false);
                setHour(Number(e.target.value));
              }}
            >
              {Array.from({ length: 24 }, (_, i) => (
                <option key={i} value={i}>
                  {String(i).padStart(2, "0")}:00
                </option>
              ))}
            </select>
          </label>

          <label>
            Area:{" "}
            <select
              value={area}
              onChange={(e) => {
                setPlaying(false);
                setArea(e.target.value);
              }}
            >
              <option>All Areas</option>
              <option>Knowledge Park III</option>
              <option>Knowledge Park V</option>
              <option>Pari Chowk</option>
              <option>Surajpur</option>
            </select>
          </label>

          <span>
            {loading ? "Updating map..." : "Map updated"}
          </span>
        </div>

        {error && (
          <div style={{ color: "#ef4444", marginTop: "10px" }}>
            {error}
          </div>
        )}

        {/* Independent map layer controls */}
        <div style={{ display: "flex", gap: "18px", flexWrap: "wrap", marginTop: "14px", alignItems: "center" }}>
          <label style={{ display: "flex", alignItems: "center", gap: "8px", color: "#e2e8f0", fontSize: "13px" }}>
            <input
              type="checkbox"
              checked={showPollution}
              onChange={(event) => setShowPollution(event.target.checked)}
            />
            Show pollution layer
          </label>
          <span style={{ color: "#94a3b8", fontSize: "12px" }}>
            Marker colour represents predicted PM2.5, independently of traffic roads.
          </span>
          {showPollution && (
            <label style={{ display: "flex", alignItems: "center", gap: "8px", color: "#e2e8f0", fontSize: "13px" }}>
              Forecast horizon:{" "}
              <select value={pollutionHorizon} onChange={(event) => setPollutionHorizon(Number(event.target.value))}>
                <option value={1}>+1 hour</option>
                <option value={6}>+6 hours</option>
                <option value={12}>+12 hours</option>
                <option value={24}>+24 hours</option>
              </select>
            </label>
          )}
        </div>

        {/* Pollution PM2.5 legend */}
        {showPollution && (
          <div style={{ display: "flex", gap: "12px", flexWrap: "wrap", marginTop: "12px", marginBottom: "8px", fontSize: "12px" }}>
            {[
              ["#16a34a", "Good ≤30"],
              ["#84cc16", "Satisfactory 31–60"],
              ["#eab308", "Moderate 61–90"],
              ["#f97316", "Poor 91–120"],
              ["#dc2626", "Very poor 121–250"],
              ["#7f1d1d", "Severe >250"],
            ].map(([color, label]) => (
              <span key={label} style={{ display: "inline-flex", alignItems: "center", gap: "5px", color: "#cbd5e1" }}>
                <span style={{ width: "10px", height: "10px", borderRadius: "50%", background: color, display: "inline-block" }} />
                {label}
              </span>
            ))}
          </div>
        )}

        {/* Map Legend */}
        <div
          style={{
            display: "flex",
            gap: "18px",
            flexWrap: "wrap",
            marginTop: "16px",
            marginBottom: "12px",
            fontSize: "13px",
          }}
        >
          {[
            ["low", "Low traffic"],
            ["moderate", "Moderate traffic"],
            ["high", "High traffic"],
            ["no_traffic", "No traffic recorded"],
          ].map(([key, label]) => (
            <span
              key={key}
              style={{
                display: "flex",
                alignItems: "center",
                gap: "7px",
              }}
            >
              <span
                style={{
                  width: "11px",
                  height: "11px",
                  borderRadius: "50%",
                  background: COLORS[key],
                }}
              />
              {label}
            </span>
          ))}
        </div>

        {/* Leaflet Map */}
        <div
          ref={mapRef}
          style={{
            height: "600px",
            width: "100%",
            borderRadius: "10px",
            overflow: "hidden",
          }}
        />

        <p style={smallLabel}>
          Traffic intensity is calculated from simulated traffic density. Grey roads indicate no simulated traffic recorded.
          Pollution marker colours show the selected-horizon PM2.5 forecast. Markers use approximate study-area centres because exact sensor coordinates are not verified.
        </p>
      </div>
    </div>
  );
}

const panelStyle = {
  background: "#111d2e",
  border: "1px solid #26364a",
  borderRadius: "10px",
  padding: "16px",
};

const highlightStyle = {
  ...panelStyle,
  borderLeft: "3px solid #38bdf8",
};

const smallLabel = {
  fontSize: "12px",
  color: "#94a3b8",
  lineHeight: 1.6,
};

const highlightValue = {
  fontSize: "25px",
  fontWeight: "700",
  color: "#38bdf8",
  margin: "8px 0",
};

const buttonStyle = {
  background: "#1e3a5f",
  color: "#ffffff",
  border: "1px solid #365577",
  borderRadius: "7px",
  padding: "9px 14px",
  cursor: "pointer",
};
