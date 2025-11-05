"use client";

import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { OrbitControls, PerspectiveCamera, useGLTF } from "@react-three/drei";
import { useRef, useMemo, useEffect, useState } from "react";
import * as THREE from "three";

// Preload the drone model
useGLTF.preload("/Simple-Quadcopter.glb");

// Drone Model Component
function DroneModel({ scale = 1 }) {
  const { scene } = useGLTF("/Simple-Quadcopter.glb");
  const clonedScene = useMemo(() => scene.clone(), [scene]);

  return (
    <primitive
      object={clonedScene}
      scale={scale}
      rotation={[0, -Math.PI / 2, 0]}
    />
  );
}

// Drone component that follows a path
function Drone({ path, agentId, color }) {
  const meshRef = useRef();
  const [currentIndex, setCurrentIndex] = useState(0);
  const [progress, setProgress] = useState(0);
  const [completed, setCompleted] = useState(false);

  // Animation speed (adjust for faster/slower movement)
  const speed = 0.01;

  useFrame(() => {
    if (!path || path.length < 2 || !meshRef.current || completed) return;

    // Update progress along current segment
    setProgress((prev) => {
      const newProgress = prev + speed;

      // Move to next segment when complete
      if (newProgress >= 1.0) {
        setCurrentIndex((idx) => {
          if (idx < path.length - 2) {
            return idx + 1;
          }
          // Mission complete - stop at end
          setCompleted(true);
          return idx;
        });
        return 0;
      }

      return newProgress;
    });

    // Interpolate position between current and next waypoint
    if (currentIndex < path.length - 1) {
      const start = path[currentIndex];
      const end = path[currentIndex + 1];

      // Linear interpolation
      // Path format: [x, y, altitude]
      // Three.js: X->X, Y->Z (horizontal plane), altitude->Y (vertical)
      const x = start[0] + (end[0] - start[0]) * progress;
      const y = start[2] + (end[2] - start[2]) * progress; // altitude
      const z = start[1] + (end[1] - start[1]) * progress; // Y coordinate

      meshRef.current.position.set(x, y, z);

      // Rotate to face direction of movement
      const direction = new THREE.Vector3(
        end[0] - start[0],
        end[2] - start[2],
        end[1] - start[1],
      );
      if (direction.length() > 0) {
        direction.normalize();
        meshRef.current.lookAt(
          meshRef.current.position.x + direction.x,
          meshRef.current.position.y + direction.y,
          meshRef.current.position.z + direction.z,
        );
      }
    }
  });

  return (
    <group ref={meshRef}>
      {/* GLTF Drone Model */}
      <DroneModel scale={0.1} />
    </group>
  );
}

// Path line visualization
function PathLine({ path, color }) {
  const points = useMemo(() => {
    if (!path || path.length === 0) return [];

    // Path is already normalized: [x, y, z] where z is altitude
    // Map to Three.js: X->X, Y->Z (horizontal), Z->Y (vertical/altitude)
    return path.map((point) => {
      return new THREE.Vector3(point[0], point[2], point[1]);
    });
  }, [path]);

  const lineGeometry = useMemo(() => {
    if (points.length < 2) return null;
    const geometry = new THREE.BufferGeometry().setFromPoints(points);
    return geometry;
  }, [points]);

  if (!lineGeometry) return null;

  return (
    <group>
      <line geometry={lineGeometry}>
        <lineBasicMaterial color={color} linewidth={5} />
      </line>
      {/* Add small spheres at waypoints for visibility */}
      {points.map((point, idx) => (
        <mesh key={idx} position={point}>
          <sphereGeometry args={[1.5, 8, 8]} />
          <meshBasicMaterial color={color} transparent opacity={0.5} />
        </mesh>
      ))}
    </group>
  );
}

// Ground plane
function Ground() {
  return (
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -1, 0]} receiveShadow>
      <planeGeometry args={[1000, 1000]} />
      <meshStandardMaterial color="#000000" />
    </mesh>
  );
}

// Grid helper
function GridHelper() {
  return (
    <gridHelper
      args={[1000, 50, "#333333", "#111111"]}
      position={[0, -0.5, 0]}
    />
  );
}

// Camera controller to auto-frame the scene
function CameraController({ paths }) {
  const { camera } = useThree();

  useEffect(() => {
    if (!paths || paths.length === 0) {
      // Default camera position when no paths
      camera.position.set(300, 200, 300);
      camera.lookAt(0, 0, 0);
      return;
    }

    // Calculate bounding box of all paths (already normalized)
    let minX = Infinity,
      maxX = -Infinity;
    let minY = Infinity,
      maxY = -Infinity;
    let minZ = Infinity,
      maxZ = -Infinity;

    paths.forEach((pathData) => {
      pathData.path.forEach((point) => {
        const x = point[0];
        const y = point[1];
        const z = point[2];

        minX = Math.min(minX, x);
        maxX = Math.max(maxX, x);
        minY = Math.min(minY, y);
        maxY = Math.max(maxY, y);
        minZ = Math.min(minZ, z);
        maxZ = Math.max(maxZ, z);
      });
    });

    // Calculate center and size
    const centerX = (minX + maxX) / 2;
    const centerY = (minY + maxY) / 2;
    const centerZ = (minZ + maxZ) / 2;

    const sizeX = maxX - minX;
    const sizeY = maxY - minY;
    const maxSize = Math.max(sizeX, sizeY, 100); // Minimum size of 100

    // Position camera to view the scene from an angle
    camera.position.set(
      centerX + maxSize * 1.2,
      maxSize * 0.8 + 50, // Add altitude offset
      centerY + maxSize * 1.2,
    );
    camera.lookAt(centerX, centerZ, centerY);
  }, [paths, camera]);

  return null;
}

// Point markers for pick and drop locations
function LocationMarker({ position, color, label }) {
  return (
    <group position={position}>
      {/* Main marker sphere */}
      <mesh>
        <sphereGeometry args={[8, 32, 32]} />
        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={1.0}
          transparent
          opacity={0.8}
        />
      </mesh>
      {/* Outer glow ring */}
      <mesh>
        <sphereGeometry args={[12, 32, 32]} />
        <meshBasicMaterial color={color} transparent opacity={0.2} side={2} />
      </mesh>
      {/* Vertical line from ground to marker */}
      <mesh position={[0, -position[1] / 2, 0]}>
        <cylinderGeometry args={[1, 1, Math.abs(position[1])]} />
        <meshBasicMaterial color={color} transparent opacity={0.5} />
      </mesh>
    </group>
  );
}

// Main visualization component
export default function VisualizationComponent({
  paths,
  isProcessing,
  pickPoint,
  dropPoint,
}) {
  // Normalize paths to be centered around origin and scaled appropriately
  const normalizedPaths = useMemo(() => {
    if (!paths || paths.length === 0) return [];

    console.log(
      `🚁 Received ${paths.length} drone paths:`,
      paths.map((p) => `Drone ${p.agent_id} → Task ${p.task_id}`),
    );

    // Find min/max for all coordinates to center and scale
    let minX = Infinity,
      maxX = -Infinity;
    let minY = Infinity,
      maxY = -Infinity;
    let minZ = Infinity,
      maxZ = -Infinity;

    paths.forEach((pathData) => {
      pathData.path.forEach((point) => {
        minX = Math.min(minX, point[0]);
        maxX = Math.max(maxX, point[0]);
        minY = Math.min(minY, point[1]);
        maxY = Math.max(maxY, point[1]);
        minZ = Math.min(minZ, point[2]);
        maxZ = Math.max(maxZ, point[2]);
      });
    });

    // Calculate center
    const centerX = (minX + maxX) / 2;
    const centerY = (minY + maxY) / 2;
    const centerZ = (minZ + maxZ) / 2;

    // Calculate scale - normalize to fit in ~200 unit space
    const rangeX = maxX - minX;
    const rangeY = maxY - minY;
    const maxRange = Math.max(rangeX, rangeY, 1);
    const scale = 200 / maxRange;

    console.log("📍 Normalizing paths:", {
      bounds: { minX, maxX, minY, maxY, minZ, maxZ },
      center: { centerX, centerY, centerZ },
      ranges: { rangeX, rangeY },
      scale,
    });
    console.log(
      "✅ Each drone takes its own optimized path - this is correct!",
    );

    // Normalize each path
    const normalized = paths.map((pathData) => ({
      ...pathData,
      path: pathData.path.map((point) => [
        (point[0] - centerX) * scale, // X centered and scaled
        (point[1] - centerY) * scale, // Y centered and scaled
        point[2], // Z (altitude) kept as-is
      ]),
    }));

    // Store normalization params for pick/drop points
    return {
      paths: normalized,
      center: { x: centerX, y: centerY, z: centerZ },
      scale,
    };
  }, [paths]);

  // Normalize pick and drop points using same transformation as paths
  const normalizedPoints = useMemo(() => {
    if (!normalizedPaths.center || !paths || paths.length === 0) {
      return { pick: null, drop: null };
    }

    // Average all first points (pick/depot)
    let pickSumX = 0,
      pickSumY = 0,
      pickSumZ = 0;
    let dropSumX = 0,
      dropSumY = 0,
      dropSumZ = 0;
    let dropCount = 0;

    paths.forEach((pathData) => {
      const path = pathData.path;
      if (path && path.length >= 2) {
        // First point (depot/pick)
        const firstPoint = path[0];
        pickSumX += firstPoint[0];
        pickSumY += firstPoint[1];
        pickSumZ += firstPoint[2];

        // Find ground-level points (altitude < 10) excluding first and last
        for (let i = 1; i < path.length - 1; i++) {
          const point = path[i];
          if (point[2] < 10) {
            // This is a ground-level drop point
            dropSumX += point[0];
            dropSumY += point[1];
            dropSumZ += point[2];
            dropCount++;
            break; // Only take first ground point found (the delivery location)
          }
        }
      }
    });

    const numPaths = paths.length;
    const pickUTM = [
      pickSumX / numPaths,
      pickSumY / numPaths,
      pickSumZ / numPaths,
    ];
    const dropUTM = [
      dropSumX / dropCount,
      dropSumY / dropCount,
      dropSumZ / dropCount,
    ];

    console.log("📍 Location markers (averaged from all paths):", {
      pickUTM,
      dropUTM,
      numPaths,
      dropCount,
    });

    return {
      pick: [
        (pickUTM[0] - normalizedPaths.center.x) * normalizedPaths.scale,
        (pickUTM[1] - normalizedPaths.center.y) * normalizedPaths.scale,
        5, // Slightly above ground for visibility
      ],
      drop: [
        (dropUTM[0] - normalizedPaths.center.x) * normalizedPaths.scale,
        (dropUTM[1] - normalizedPaths.center.y) * normalizedPaths.scale,
        5, // Slightly above ground for visibility
      ],
    };
  }, [normalizedPaths, paths]);

  // Generate distinct colors for each drone - monochrome with white accent
  const droneColors = useMemo(() => {
    const colors = [
      "#FFFFFF", // Pure white
      "#CCCCCC", // Light gray
      "#AAAAAA", // Gray
      "#888888", // Medium gray
      "#FFFFFF", // Pure white (repeat)
      "#CCCCCC", // Light gray (repeat)
      "#AAAAAA", // Gray (repeat)
      "#888888", // Medium gray (repeat)
      "#FFFFFF", // Pure white (repeat)
      "#CCCCCC", // Light gray (repeat)
    ];
    return colors;
  }, []);

  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        background: "#000000",
        position: "relative",
      }}
    >
      {/* Loading Overlay */}
      {isProcessing && (
        <div
          style={{
            position: "absolute",
            top: 0,
            left: 0,
            width: "100%",
            height: "100%",
            backgroundColor: "rgba(0, 0, 0, 0.7)",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 10,
            fontFamily: "'Roboto Mono', monospace",
            color: "#ffffff",
          }}
        >
          <div
            style={{
              border: "1px solid #ffffff",
              padding: "2rem",
              textTransform: "uppercase",
              letterSpacing: "0.1em",
              fontSize: "14px",
            }}
          >
            <div style={{ marginBottom: "1rem", color: "#00ff00" }}>
              [ OPTIMIZATION IN PROGRESS ]
            </div>
            <div style={{ fontSize: "12px", color: "#888888" }}>
              STAGE 1: COORDINATE TRANSFORMATION
            </div>
            <div style={{ fontSize: "12px", color: "#888888" }}>
              STAGE 2: TASK ASSIGNMENT (GA)
            </div>
            <div style={{ fontSize: "12px", color: "#888888" }}>
              STAGE 3: PATH PLANNING (PSO)
            </div>
            <div
              style={{
                marginTop: "1rem",
                fontSize: "12px",
                color: "#ffffff",
                animation: "pulse 2s infinite",
              }}
            >
              COMPUTING...
            </div>
          </div>
        </div>
      )}
      <Canvas shadows>
        {/* Lighting - brighter for better visibility */}
        <ambientLight intensity={0.5} />
        <pointLight position={[200, 200, 200]} intensity={1.0} castShadow />
        <pointLight position={[-200, 100, -200]} intensity={0.8} />
        <pointLight position={[0, 300, 0]} intensity={0.6} color="#00ff00" />
        <directionalLight
          position={[100, 200, 100]}
          intensity={0.8}
          castShadow
          shadow-mapSize-width={2048}
          shadow-mapSize-height={2048}
        />

        {/* Camera */}
        <PerspectiveCamera makeDefault position={[300, 200, 300]} fov={60} />
        <CameraController paths={normalizedPaths.paths || []} />

        {/* Controls */}
        <OrbitControls
          enableDamping
          dampingFactor={0.05}
          minDistance={50}
          maxDistance={1000}
        />

        {/* Scene Elements */}
        <Ground />
        <GridHelper />

        {/* Debug: Origin marker */}
        <mesh position={[0, 0, 0]}>
          <sphereGeometry args={[5, 16, 16]} />
          <meshBasicMaterial color="#ff0000" />
        </mesh>

        {/* Render drones and paths */}
        {normalizedPaths.paths && normalizedPaths.paths.length > 0 ? (
          normalizedPaths.paths.map((pathData, index) => {
            const color = droneColors[index % droneColors.length];
            return (
              <group key={`agent-${pathData.agent_id}-${index}`}>
                <Drone
                  path={pathData.path}
                  agentId={pathData.agent_id}
                  color={color}
                />
                <PathLine path={pathData.path} color={color} />
              </group>
            );
          })
        ) : (
          // Placeholder when no paths
          <group>
            <mesh position={[0, 10, 0]}>
              <boxGeometry args={[10, 10, 10]} />
              <meshStandardMaterial color="#222222" wireframe />
            </mesh>
          </group>
        )}

        {/* Axes helper - minimal visibility */}
        <axesHelper args={[50]} />
      </Canvas>
    </div>
  );
}
