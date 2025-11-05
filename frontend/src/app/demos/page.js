"use client";

import { Canvas } from "@react-three/fiber";
import { OrbitControls, PerspectiveCamera } from "@react-three/drei";
import { useState } from "react";
import AgriculturalDemo from "@/components/demos/AgriculturalDemo";
import LogisticsDemo from "@/components/demos/LogisticsDemo";
import RetailDemo from "@/components/demos/RetailDemo";

export default function DemosPage() {
  const [activeDemo, setActiveDemo] = useState("agricultural");

  const demos = [
    {
      id: "agricultural",
      name: "AGRICULTURAL",
      description: "Precision farming with autonomous drone surveillance",
    },
    {
      id: "logistics",
      name: "LOGISTICS",
      description: "Inter-hub package transfer and warehouse automation",
    },
    {
      id: "retail",
      name: "RETAIL DELIVERY",
      description: "Last-mile urban delivery optimization",
    },
  ];

  return (
    <div className="min-h-screen bg-black text-white">
      {/* Header */}
      <div className="border-b border-white/20 bg-black/95 backdrop-blur-sm sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <h1 className="text-2xl font-mono uppercase tracking-wider mb-2">
            <span className="text-green-400">[</span>
            APPLICATION DEMOS
            <span className="text-green-400">]</span>
          </h1>
          <p className="font-mono text-xs text-white/60">
            REAL-TIME 3D VISUALIZATION OF DRONE USE CASES
          </p>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="border-b border-white/20 bg-black/80">
        <div className="max-w-7xl mx-auto px-4">
          <div className="flex space-x-1 py-2">
            {demos.map((demo) => (
              <button
                key={demo.id}
                onClick={() => setActiveDemo(demo.id)}
                className={`px-6 py-3 font-mono text-xs uppercase tracking-wider transition-all ${
                  activeDemo === demo.id
                    ? "text-green-400 border border-green-400/50 bg-green-400/10"
                    : "text-white/70 hover:text-green-400 hover:border hover:border-green-400/30 hover:bg-green-400/5"
                }`}
              >
                {demo.name}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Demo Description */}
      <div className="border-b border-white/20 bg-black/90">
        <div className="max-w-7xl mx-auto px-4 py-3">
          <div className="flex items-center justify-between">
            <p className="font-mono text-xs text-white/80">
              <span className="text-green-400">▸</span>{" "}
              {demos.find((d) => d.id === activeDemo)?.description}
            </p>
            <div className="flex items-center space-x-4 font-mono text-xs text-white/60">
              <span>
                <span className="text-green-400">MOUSE:</span> ROTATE
              </span>
              <span>
                <span className="text-green-400">SCROLL:</span> ZOOM
              </span>
              <span>
                <span className="text-green-400">STATUS:</span>{" "}
                <span className="text-green-400">● ACTIVE</span>
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Canvas Container */}
      <div
        style={{
          width: "100%",
          height: "calc(100vh - 220px)",
          background: "linear-gradient(to bottom, #000000, #0a0a0a)",
          position: "relative",
        }}
      >
        <Canvas shadows>
          {/* Camera */}
          <PerspectiveCamera
            makeDefault
            position={
              activeDemo === "agricultural"
                ? [80, 40, 80]
                : activeDemo === "logistics"
                ? [100, 60, 100]
                : [120, 70, 120]
            }
            fov={60}
          />

          {/* Controls */}
          <OrbitControls
            enableDamping
            dampingFactor={0.05}
            minDistance={30}
            maxDistance={300}
            maxPolarAngle={Math.PI / 2}
          />

          {/* Render active demo */}
          {activeDemo === "agricultural" && <AgriculturalDemo />}
          {activeDemo === "logistics" && <LogisticsDemo />}
          {activeDemo === "retail" && <RetailDemo />}
        </Canvas>

        {/* Scene Info Overlay */}
        <div className="absolute bottom-4 left-4 bg-black/80 border border-white/20 p-4 font-mono text-xs">
          <div className="text-green-400 mb-2 uppercase tracking-wider">
            [ SCENE INFO ]
          </div>
          <div className="space-y-1 text-white/70">
            {activeDemo === "agricultural" && (
              <>
                <div>• SINGLE DRONE PATROL</div>
                <div>• FIGURE-8 FLIGHT PATH</div>
                <div>• PARTICLE MOTION TRAIL</div>
                <div>• ANIMATED TERRAIN GRID</div>
              </>
            )}
            {activeDemo === "logistics" && (
              <>
                <div>• TWO-WAY HUB TRANSFER</div>
                <div>• SYNCHRONIZED DRONES</div>
                <div>• PACKAGE ATTACHMENT</div>
                <div>• ARC TRAJECTORY PATHS</div>
              </>
            )}
            {activeDemo === "retail" && (
              <>
                <div>• 5 DELIVERY DRONES</div>
                <div>• 8 URBAN BUILDINGS</div>
                <div>• CENTRAL DISTRIBUTION HUB</div>
                <div>• GLOWING DELIVERY ICONS</div>
              </>
            )}
          </div>
        </div>

        {/* Performance Stats */}
        <div className="absolute top-4 right-4 bg-black/80 border border-green-400/30 p-3 font-mono text-xs">
          <div className="text-green-400">[ RENDER STATUS ]</div>
          <div className="text-white/70 mt-1">REAL-TIME: ON</div>
          <div className="text-white/70">SHADOWS: ON</div>
          <div className="text-white/70">ANTIALIASING: ON</div>
        </div>
      </div>

      {/* Legend Footer */}
      <div className="border-t border-white/20 bg-black">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 font-mono text-xs">
            <div className="border border-white/10 p-3">
              <div className="text-green-400 mb-2 uppercase">
                [ AGRICULTURAL ]
              </div>
              <p className="text-white/60 leading-relaxed">
                Monitor crop health, optimize irrigation, and survey large farms
                with precision autonomous flight patterns. Particle trails
                visualize coverage areas.
              </p>
            </div>
            <div className="border border-white/10 p-3">
              <div className="text-green-400 mb-2 uppercase">[ LOGISTICS ]</div>
              <p className="text-white/60 leading-relaxed">
                Automate warehouse-to-warehouse transfers with coordinated drone
                fleets. Real-time package tracking with collision-free routing
                between hubs.
              </p>
            </div>
            <div className="border border-white/10 p-3">
              <div className="text-green-400 mb-2 uppercase">
                [ RETAIL DELIVERY ]
              </div>
              <p className="text-white/60 leading-relaxed">
                Enable same-day urban delivery with multi-drone coordination.
                Central hub dispatches to residential and commercial buildings
                with visual delivery confirmation.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
