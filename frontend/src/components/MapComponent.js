"use client";

import {
  MapContainer,
  TileLayer,
  Marker,
  Popup,
  useMapEvents,
} from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

// Fix for default marker icons in Next.js
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl:
    "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
  iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
});

// Custom icons for pick and drop points
const pickIcon = new L.Icon({
  iconUrl:
    "https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-green.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41],
});

const dropIcon = new L.Icon({
  iconUrl:
    "https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-red.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41],
});

// Component to handle map click events
function MapClickHandler({ onMapClick }) {
  useMapEvents({
    click: (e) => {
      onMapClick(e.latlng);
    },
  });
  return null;
}

export default function MapComponent({
  pickPoint,
  dropPoint,
  onMapClick,
  placementMode,
}) {
  // Default center (New York City)
  const defaultCenter = [40.7128, -74.006];
  const defaultZoom = 13;

  // Calculate map center based on pins
  const getMapCenter = () => {
    const points = [
      ...(pickPoint ? [pickPoint] : []),
      ...(dropPoint ? [dropPoint] : []),
    ];

    if (points.length === 0) {
      return defaultCenter;
    }

    const avgLat = points.reduce((sum, p) => sum + p.lat, 0) / points.length;
    const avgLon = points.reduce((sum, p) => sum + p.lon, 0) / points.length;

    return [avgLat, avgLon];
  };

  return (
    <div className="w-full h-full relative">
      <MapContainer
        center={getMapCenter()}
        zoom={defaultZoom}
        style={{ height: "100%", width: "100%" }}
        className="z-0"
      >
        {/* Dark Base Map Tile Layer */}
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
        />

        {/* Click Handler */}
        <MapClickHandler onMapClick={onMapClick} />

        {/* Pick Point Marker */}
        {pickPoint && (
          <Marker position={[pickPoint.lat, pickPoint.lon]} icon={pickIcon}>
            <Popup>
              <div className="text-xs font-mono">
                <strong>[ PICK POINT ]</strong>
                <br />
                {pickPoint.lat.toFixed(6)}, {pickPoint.lon.toFixed(6)}
              </div>
            </Popup>
          </Marker>
        )}

        {/* Drop Point Marker */}
        {dropPoint && (
          <Marker position={[dropPoint.lat, dropPoint.lon]} icon={dropIcon}>
            <Popup>
              <div className="text-xs font-mono">
                <strong>[ DROP POINT ]</strong>
                <br />
                {dropPoint.lat.toFixed(6)}, {dropPoint.lon.toFixed(6)}
              </div>
            </Popup>
          </Marker>
        )}

        {/* Placement Mode Indicator */}
        <div
          style={{
            position: "absolute",
            top: "10px",
            right: "10px",
            zIndex: 1000,
            backgroundColor: "#000000",
            color: "#ffffff",
            padding: "8px 12px",
            border: "1px solid #ffffff",
            fontFamily: "'Roboto Mono', monospace",
            fontSize: "10px",
            textTransform: "uppercase",
            letterSpacing: "0.05em",
          }}
        >
          MODE: {placementMode === "pick" ? "[ PICK POINT ]" : "[ DROP POINT ]"}
        </div>
      </MapContainer>
    </div>
  );
}
