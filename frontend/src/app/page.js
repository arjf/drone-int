"use client";

import { useState, useCallback, useEffect } from "react";
import dynamic from "next/dynamic";
import VisualizationComponent from "@/components/VisualizationComponent";
import { useOptimizationSocket } from "@/hooks/useOptimizationSocket";

// Dynamically import MapComponent with SSR disabled (Leaflet requires window)
const MapComponent = dynamic(() => import("@/components/MapComponent"), {
  ssr: false,
  loading: () => (
    <div className="w-full h-full flex items-center justify-center bg-black">
      <p className="text-white font-mono uppercase">[ LOADING MAP... ]</p>
    </div>
  ),
});

export default function Home() {
  // Pin state for map markers - initialize from localStorage
  const [pickPoint, setPickPoint] = useState(null);
  const [dropPoint, setDropPoint] = useState(null);

  // Delivery configuration - initialize from localStorage
  const [numDeliverables, setNumDeliverables] = useState(5);
  const [avgDeliverableWeight, setAvgDeliverableWeight] = useState(2.5); // kg
  const [droneCarryCapacity, setDroneCarryCapacity] = useState(5.0); // kg

  // Placement mode: which type of pin to add on click
  const [placementMode, setPlacementMode] = useState("pick"); // 'pick', 'drop'

  // Load persisted state on mount
  useEffect(() => {
    if (typeof window !== "undefined") {
      const savedPickPoint = localStorage.getItem("pickPoint");
      const savedDropPoint = localStorage.getItem("dropPoint");
      const savedNumDeliverables = localStorage.getItem("numDeliverables");
      const savedAvgWeight = localStorage.getItem("avgDeliverableWeight");
      const savedDroneCapacity = localStorage.getItem("droneCarryCapacity");
      const savedPaths = localStorage.getItem("calculatedPaths");

      if (savedPickPoint) setPickPoint(JSON.parse(savedPickPoint));
      if (savedDropPoint) setDropPoint(JSON.parse(savedDropPoint));
      if (savedNumDeliverables)
        setNumDeliverables(Number(savedNumDeliverables));
      if (savedAvgWeight) setAvgDeliverableWeight(Number(savedAvgWeight));
      if (savedDroneCapacity) setDroneCarryCapacity(Number(savedDroneCapacity));
      if (savedPaths) setCalculatedPaths(JSON.parse(savedPaths));
    }
  }, []);

  // Persist state changes to localStorage
  useEffect(() => {
    if (typeof window !== "undefined" && pickPoint) {
      localStorage.setItem("pickPoint", JSON.stringify(pickPoint));
    }
  }, [pickPoint]);

  useEffect(() => {
    if (typeof window !== "undefined" && dropPoint) {
      localStorage.setItem("dropPoint", JSON.stringify(dropPoint));
    }
  }, [dropPoint]);

  useEffect(() => {
    if (typeof window !== "undefined") {
      localStorage.setItem("numDeliverables", numDeliverables.toString());
    }
  }, [numDeliverables]);

  useEffect(() => {
    if (typeof window !== "undefined") {
      localStorage.setItem(
        "avgDeliverableWeight",
        avgDeliverableWeight.toString(),
      );
    }
  }, [avgDeliverableWeight]);

  useEffect(() => {
    if (typeof window !== "undefined") {
      localStorage.setItem("droneCarryCapacity", droneCarryCapacity.toString());
    }
  }, [droneCarryCapacity]);

  // Calculated paths from backend
  const [calculatedPaths, setCalculatedPaths] = useState([]);

  // Persist calculated paths
  useEffect(() => {
    if (typeof window !== "undefined" && calculatedPaths.length > 0) {
      localStorage.setItem("calculatedPaths", JSON.stringify(calculatedPaths));
      console.log("Saved paths to localStorage:", calculatedPaths);
    }
  }, [calculatedPaths]);

  // Debug: Log when paths change
  useEffect(() => {
    console.log("calculatedPaths updated:", calculatedPaths);
  }, [calculatedPaths]);

  // WebSocket hook - wrap setCalculatedPaths to add logging
  const handlePathsReceived = useCallback((paths) => {
    console.log("Paths received in page component:", paths);
    setCalculatedPaths(paths);
  }, []);

  const { status, error, runOptimization } =
    useOptimizationSocket(handlePathsReceived);

  // Handle map clicks to add pins
  const handleMapClick = useCallback(
    (latlng) => {
      const newPin = { lat: latlng.lat, lon: latlng.lng };

      switch (placementMode) {
        case "pick":
          setPickPoint(newPin);
          break;
        case "drop":
          setDropPoint(newPin);
          break;
      }
    },
    [placementMode],
  );

  // Clear all pins and localStorage
  const clearAll = () => {
    setPickPoint(null);
    setDropPoint(null);
    setCalculatedPaths([]);

    // Clear persisted state
    if (typeof window !== "undefined") {
      localStorage.removeItem("pickPoint");
      localStorage.removeItem("dropPoint");
      localStorage.removeItem("calculatedPaths");
    }
  };

  // Run optimization
  const handleRunSimulation = () => {
    if (!pickPoint) {
      alert("[ ERROR: PLACE PICK POINT FIRST ]");
      return;
    }

    if (!dropPoint) {
      alert("[ ERROR: PLACE DROP POINT FIRST ]");
      return;
    }

    // Calculate required trips
    const totalWeight = avgDeliverableWeight * numDeliverables;
    const requiredTrips = Math.ceil(totalWeight / droneCarryCapacity);

    // Prepare payload for backend - 4 fixed drones at pick point
    const agents = [pickPoint, pickPoint, pickPoint, pickPoint]; // 4 drones at depot

    // Create tasks for each trip - drones need to go to drop point and return
    const tasks = [];
    for (let trip = 0; trip < requiredTrips; trip++) {
      tasks.push(dropPoint); // Each trip goes to drop point
    }

    const obstacles = []; // No obstacles in this version

    // Send to backend via WebSocket with trip metadata
    runOptimization({
      agents,
      tasks,
      obstacles,
      metadata: {
        requiredTrips,
        totalWeight,
        droneCapacity: droneCarryCapacity,
        numDeliverables,
        avgDeliverableWeight,
      },
    });
  };

  return (
    <main className="flex h-[calc(100vh-4rem)] w-screen flex-row bg-black text-white font-mono overflow-hidden">
      {/* LEFT COLUMN - 3D VISUALIZATION */}
      <div className="w-1/2 bg-black relative border-r border-white">
        <VisualizationComponent
          paths={calculatedPaths}
          isProcessing={status === "processing"}
          pickPoint={pickPoint}
          dropPoint={dropPoint}
        />
      </div>

      {/* RIGHT COLUMN - CONTROLS & INFO */}
      <div className="w-1/2 bg-black flex flex-col overflow-hidden">
        {/* Header */}
        <header className="border-b border-white px-8 py-6">
          <div className="flex items-center justify-between">
            <h1 className="text-xl uppercase tracking-wider">
              [ OPTIMIZED DELIVERY USING MARL ]
            </h1>
            <div
              className={`px-4 py-2 border uppercase text-sm tracking-wider ${
                status === "idle"
                  ? "border-gray-600 text-gray-600"
                  : status === "processing"
                    ? "border-white text-white animate-pulse"
                    : status === "complete"
                      ? "border-white text-white"
                      : "border-white text-white"
              }`}
            >
              {status === "idle" && "[ READY ]"}
              {status === "processing" && "[ COMPUTING... ]"}
              {status === "complete" && "[ COMPLETE ]"}
              {status === "error" && "[ WAITING ]"}
            </div>
          </div>
        </header>

        {/* Main Content Area */}
        <div className="flex-1 overflow-y-auto px-8 py-6 space-y-8">
          {/* Map Section */}
          <section>
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">
              [ 01. MAP INTERFACE ]
            </h2>

            {/* Placement Mode Selection */}
            <div className="mb-4 space-y-2">
              <div className="text-xs uppercase text-gray-500">
                SELECT MODE:
              </div>
              <div className="flex gap-4">
                <button
                  onClick={() => setPlacementMode("pick")}
                  className={`px-6 py-3 border uppercase tracking-wider transition-all ${
                    placementMode === "pick"
                      ? "border-white text-white bg-white text-black"
                      : "border-gray-600 text-gray-600 hover:border-white hover:text-white"
                  }`}
                >
                  PICK POINT
                </button>
                <button
                  onClick={() => setPlacementMode("drop")}
                  className={`px-6 py-3 border uppercase tracking-wider transition-all ${
                    placementMode === "drop"
                      ? "border-white text-white bg-white text-black"
                      : "border-gray-600 text-gray-600 hover:border-white hover:text-white"
                  }`}
                >
                  DROP POINT
                </button>
              </div>
            </div>

            {/* Map Container */}
            <div className="border border-white h-64">
              <MapComponent
                pickPoint={pickPoint}
                dropPoint={dropPoint}
                onMapClick={handleMapClick}
                placementMode={placementMode}
              />
            </div>

            {/* Pin Status */}
            <div className="mt-4 space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-500">PICK POINT:</span>
                <span className="font-mono">
                  {pickPoint
                    ? `${pickPoint.lat.toFixed(4)}, ${pickPoint.lon.toFixed(4)}`
                    : "[ NOT SET ]"}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">DROP POINT:</span>
                <span className="font-mono">
                  {dropPoint
                    ? `${dropPoint.lat.toFixed(4)}, ${dropPoint.lon.toFixed(4)}`
                    : "[ NOT SET ]"}
                </span>
              </div>
            </div>
          </section>

          {/* Delivery Configuration Section */}
          <section>
            <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">
              [ 02. DELIVERY PARAMETERS ]
            </h2>

            {/* Number of Deliverables */}
            <div className="mb-6">
              <div className="flex justify-between mb-2">
                <label className="text-xs uppercase text-gray-500">
                  NUM DELIVERABLES:
                </label>
                <span className="text-sm font-mono">{numDeliverables}</span>
              </div>
              <input
                type="range"
                min="1"
                max="20"
                value={numDeliverables}
                onChange={(e) => setNumDeliverables(parseInt(e.target.value))}
                className="w-full h-1 bg-gray-800 appearance-none cursor-pointer slider"
                style={{
                  background: `linear-gradient(to right, white 0%, white ${(numDeliverables / 20) * 100}%, #1f1f1f ${(numDeliverables / 20) * 100}%, #1f1f1f 100%)`,
                }}
              />
              <div className="flex justify-between text-xs text-gray-600 mt-1">
                <span>1</span>
                <span>20</span>
              </div>
            </div>

            {/* Average Deliverable Weight */}
            <div className="mb-6">
              <div className="flex justify-between mb-2">
                <label className="text-xs uppercase text-gray-500">
                  AVG DELIVERABLE WEIGHT:
                </label>
                <span className="text-sm font-mono">
                  {avgDeliverableWeight.toFixed(1)} KG
                </span>
              </div>
              <input
                type="range"
                min="0.5"
                max="10"
                step="0.1"
                value={avgDeliverableWeight}
                onChange={(e) =>
                  setAvgDeliverableWeight(parseFloat(e.target.value))
                }
                className="w-full h-1 bg-gray-800 appearance-none cursor-pointer slider"
                style={{
                  background: `linear-gradient(to right, white 0%, white ${((avgDeliverableWeight - 0.5) / 9.5) * 100}%, #1f1f1f ${((avgDeliverableWeight - 0.5) / 9.5) * 100}%, #1f1f1f 100%)`,
                }}
              />
              <div className="flex justify-between text-xs text-gray-600 mt-1">
                <span>0.5 KG</span>
                <span>10.0 KG</span>
              </div>
            </div>

            {/* Drone Carry Capacity */}
            <div className="mb-6">
              <div className="flex justify-between mb-2">
                <label className="text-xs uppercase text-gray-500">
                  DRONE CAPACITY:
                </label>
                <span className="text-sm font-mono">
                  {droneCarryCapacity.toFixed(1)} KG
                </span>
              </div>
              <input
                type="range"
                min="1"
                max="20"
                step="0.1"
                value={droneCarryCapacity}
                onChange={(e) =>
                  setDroneCarryCapacity(parseFloat(e.target.value))
                }
                className="w-full h-1 bg-gray-800 appearance-none cursor-pointer slider"
                style={{
                  background: `linear-gradient(to right, white 0%, white ${((droneCarryCapacity - 1) / 19) * 100}%, #1f1f1f ${((droneCarryCapacity - 1) / 19) * 100}%, #1f1f1f 100%)`,
                }}
              />
              <div className="flex justify-between text-xs text-gray-600 mt-1">
                <span>1.0 KG</span>
                <span>20.0 KG</span>
              </div>
            </div>

            {/* Capacity Warning */}
            {avgDeliverableWeight * numDeliverables > droneCarryCapacity && (
              <div className="border border-white p-3 text-xs">
                <div className="uppercase text-gray-500 mb-1">[ WARNING ]</div>
                <div className="text-white">
                  TOTAL WEIGHT (
                  {(avgDeliverableWeight * numDeliverables).toFixed(1)} KG)
                  EXCEEDS DRONE CAPACITY ({droneCarryCapacity.toFixed(1)} KG)
                </div>
                <div className="text-gray-500 mt-1">
                  MULTIPLE TRIPS REQUIRED:{" "}
                  {Math.ceil(
                    (avgDeliverableWeight * numDeliverables) /
                      droneCarryCapacity,
                  )}
                </div>
              </div>
            )}
          </section>

          {/* Error Display */}
          {error && (
            <section>
              <div className="border border-white p-4 text-sm">
                <div className="uppercase text-gray-500 mb-2">
                  [ SYSTEM ERROR ]
                </div>
                <div className="text-white font-mono">{error}</div>
              </div>
            </section>
          )}

          {/* Results Summary */}
          {calculatedPaths.length > 0 && (
            <section>
              <h2 className="text-sm uppercase tracking-wider text-gray-500 mb-4">
                [ 03. OPTIMIZATION RESULTS ]
              </h2>
              <div className="space-y-2 text-sm font-mono">
                <div className="flex justify-between">
                  <span className="text-gray-500">PATHS GENERATED:</span>
                  <span>{calculatedPaths.length}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">STATUS:</span>
                  <span>[ ACTIVE ]</span>
                </div>
              </div>
            </section>
          )}
        </div>

        {/* Footer Actions */}
        <footer className="border-t border-white px-8 py-6">
          <div className="flex gap-4">
            <button
              onClick={handleRunSimulation}
              disabled={status === "processing" || !pickPoint || !dropPoint}
              className="flex-1 border border-white px-6 py-4 uppercase tracking-wider hover:bg-white hover:text-black disabled:opacity-30 disabled:cursor-not-allowed disabled:hover:bg-transparent disabled:hover:text-white transition-all text-sm"
            >
              {status === "processing"
                ? "[ PROCESSING... ]"
                : "[ RUN OPTIMIZATION ]"}
            </button>
            <button
              onClick={clearAll}
              className="border border-gray-600 px-6 py-4 uppercase tracking-wider text-gray-600 hover:border-white hover:text-white transition-all text-sm"
            >
              [ CLEAR ]
            </button>
          </div>
        </footer>
      </div>
    </main>
  );
}
