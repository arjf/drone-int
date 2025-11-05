"use client";

import { useRef, useMemo, useState } from "react";
import { useFrame } from "@react-three/fiber";
import { useGLTF } from "@react-three/drei";
import * as THREE from "three";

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

// Simple building
function Building({ position, width, depth, height, color }) {
  const roofColor = useMemo(() => {
    return new THREE.Color(color).multiplyScalar(0.7);
  }, [color]);

  return (
    <group position={position}>
      {/* Main building structure */}
      <mesh position={[0, height / 2, 0]} castShadow receiveShadow>
        <boxGeometry args={[width, height, depth]} />
        <meshStandardMaterial
          color={color}
          metalness={0.3}
          roughness={0.7}
        />
      </mesh>

      {/* Roof */}
      <mesh position={[0, height + 0.5, 0]}>
        <boxGeometry args={[width + 0.5, 1, depth + 0.5]} />
        <meshStandardMaterial color={roofColor} />
      </mesh>

      {/* Windows - create grid pattern */}
      {Array.from({ length: Math.floor(height / 5) }).map((_, floor) =>
        Array.from({ length: 3 }).map((_, col) => (
          <mesh
            key={`window-${floor}-${col}`}
            position={[
              (col - 1) * (width / 4),
              floor * 5 + 3,
              depth / 2 + 0.1,
            ]}
          >
            <planeGeometry args={[1.5, 2]} />
            <meshStandardMaterial
              color="#ffff99"
              emissive="#ffff99"
              emissiveIntensity={0.5}
            />
          </mesh>
        ))
      )}

      {/* Landing pad on roof */}
      <mesh position={[0, height + 1.1, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[width / 3, 16]} />
        <meshStandardMaterial
          color="#ffff00"
          emissive="#ffff00"
          emissiveIntensity={0.5}
        />
      </mesh>

      {/* Pad light */}
      <pointLight
        position={[0, height + 2, 0]}
        color="#ffff00"
        intensity={1}
        distance={15}
      />
    </group>
  );
}

// Glowing delivery icon
function DeliveryIcon({ position, visible }) {
  const iconRef = useRef();

  useFrame(({ clock }) => {
    if (!iconRef.current || !visible) return;
    const time = clock.getElapsedTime();

    // Pulse effect
    const scale = 1 + Math.sin(time * 4) * 0.2;
    iconRef.current.scale.set(scale, scale, scale);

    // Rotate
    iconRef.current.rotation.y = time * 2;
  });

  if (!visible) return null;

  return (
    <group ref={iconRef} position={position}>
      {/* Icon box */}
      <mesh>
        <boxGeometry args={[1.5, 1.5, 1.5]} />
        <meshStandardMaterial
          color="#00ff00"
          emissive="#00ff00"
          emissiveIntensity={1.5}
          transparent
          opacity={0.8}
        />
      </mesh>

      {/* Outer glow */}
      <mesh>
        <sphereGeometry args={[1.5, 16, 16]} />
        <meshBasicMaterial
          color="#00ff00"
          transparent
          opacity={0.2}
          side={THREE.BackSide}
        />
      </mesh>

      {/* Light */}
      <pointLight color="#00ff00" intensity={2} distance={10} />
    </group>
  );
}

// Delivery drone that flies between buildings
function DeliveryDrone({ route, delay = 0, color, droneId }) {
  const droneRef = useRef();
  const [showIcon, setShowIcon] = useState(false);
  const deliveryIconPos = useRef(new THREE.Vector3());

  useFrame(({ clock }) => {
    if (!droneRef.current) return;

    const time = (clock.getElapsedTime() + delay) * 0.3;
    const cycleLength = route.length;
    const progress = (time % cycleLength) / cycleLength;

    // Current segment
    const segmentIndex = Math.floor(progress * route.length);
    const nextIndex = (segmentIndex + 1) % route.length;
    const segmentProgress = (progress * route.length) % 1;

    const start = route[segmentIndex];
    const end = route[nextIndex];

    // Smooth interpolation
    const x = THREE.MathUtils.lerp(start.x, end.x, segmentProgress);
    const y = THREE.MathUtils.lerp(start.y, end.y, segmentProgress);
    const z = THREE.MathUtils.lerp(start.z, end.z, segmentProgress);

    droneRef.current.position.set(x, y, z);

    // Face direction of travel
    const direction = new THREE.Vector3(
      end.x - start.x,
      0,
      end.z - start.z
    ).normalize();

    if (direction.length() > 0) {
      const angle = Math.atan2(direction.x, direction.z);
      droneRef.current.rotation.y = -angle + Math.PI / 2;
    }

    // Show delivery icon when at low altitude (dropping off)
    const shouldShowIcon = y < 15 && segmentProgress > 0.4 && segmentProgress < 0.8;
    setShowIcon(shouldShowIcon);

    if (shouldShowIcon) {
      deliveryIconPos.current.set(x, y - 3, z);
    }
  });

  return (
    <>
      <group ref={droneRef}>
        <DroneModel scale={0.1} />
        <pointLight color={color} intensity={0.6} distance={12} />
      </group>
      <DeliveryIcon position={deliveryIconPos.current} visible={showIcon} />
    </>
  );
}

// City ground
function CityGround() {
  return (
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.5, 0]} receiveShadow>
      <planeGeometry args={[300, 300]} />
      <meshStandardMaterial
        color="#2a2a2a"
        metalness={0.4}
        roughness={0.6}
      />
    </mesh>
  );
}

// Street grid
function Streets() {
  const streets = useMemo(() => {
    const streetPositions = [];
    const streetSize = 300;
    const gridCount = 6;

    for (let i = -gridCount; i <= gridCount; i++) {
      const offset = (i * streetSize) / gridCount;
      // Horizontal streets
      streetPositions.push({
        position: [0, 0.1, offset],
        rotation: [0, 0, 0],
        scale: [streetSize, 1, 4],
      });
      // Vertical streets
      streetPositions.push({
        position: [offset, 0.1, 0],
        rotation: [0, Math.PI / 2, 0],
        scale: [streetSize, 1, 4],
      });
    }

    return streetPositions;
  }, []);

  return (
    <group>
      {streets.map((street, i) => (
        <mesh
          key={i}
          position={street.position}
          rotation={street.rotation}
        >
          <planeGeometry args={[street.scale[0], street.scale[2]]} />
          <meshStandardMaterial
            color="#1a1a1a"
            roughness={0.9}
          />
        </mesh>
      ))}
    </group>
  );
}

// Ambient city particles (atmosphere)
function CityParticles() {
  const particlesRef = useRef();
  const particleCount = 100;

  const particles = useMemo(() => {
    const positions = new Float32Array(particleCount * 3);
    const velocities = new Float32Array(particleCount);

    for (let i = 0; i < particleCount; i++) {
      positions[i * 3] = (Math.random() - 0.5) * 200;
      positions[i * 3 + 1] = Math.random() * 50;
      positions[i * 3 + 2] = (Math.random() - 0.5) * 200;
      velocities[i] = 0.02 + Math.random() * 0.05;
    }

    return { positions, velocities };
  }, []);

  useFrame(() => {
    if (!particlesRef.current) return;

    const positions = particlesRef.current.geometry.attributes.position.array;

    for (let i = 0; i < particleCount; i++) {
      positions[i * 3 + 1] += particles.velocities[i];

      // Reset if too high
      if (positions[i * 3 + 1] > 60) {
        positions[i * 3 + 1] = 0;
      }
    }

    particlesRef.current.geometry.attributes.position.needsUpdate = true;
  });

  return (
    <points ref={particlesRef}>
      <bufferGeometry>
        <bufferAttribute
          attach="attributes-position"
          count={particleCount}
          array={particles.positions}
          itemSize={3}
        />
      </bufferGeometry>
      <pointsMaterial
        size={0.5}
        color="#ffffff"
        transparent
        opacity={0.3}
        sizeAttenuation
      />
    </points>
  );
}

export default function RetailDemo() {
  // Building positions
  const buildings = useMemo(() => [
    { pos: [-60, 0, -50], w: 15, d: 15, h: 30, color: "#4a4a5e" },
    { pos: [0, 0, -50], w: 12, d: 12, h: 25, color: "#5a4a5a" },
    { pos: [60, 0, -50], w: 18, d: 18, h: 35, color: "#4a5a5a" },
    { pos: [-60, 0, 0], w: 14, d: 14, h: 28, color: "#5a5a6a" },
    { pos: [60, 0, 0], w: 16, d: 16, h: 32, color: "#4a4a6a" },
    { pos: [-60, 0, 50], w: 13, d: 13, h: 26, color: "#5a4a6a" },
    { pos: [0, 0, 50], w: 17, d: 17, h: 34, color: "#4a5a6a" },
    { pos: [60, 0, 50], w: 15, d: 15, h: 29, color: "#5a5a5a" },
  ], []);

  // Drone routes (circular paths between buildings)
  const droneRoutes = useMemo(() => {
    return [
      // Drone 1: Central hub to outer buildings
      [
        { x: 0, y: 30, z: 0 },
        { x: -60, y: 35, z: -50 },
        { x: -60, y: 10, z: -50 },
        { x: -60, y: 35, z: -50 },
        { x: 0, y: 30, z: 0 },
      ],
      // Drone 2: Different route
      [
        { x: 0, y: 30, z: 0 },
        { x: 60, y: 35, z: 50 },
        { x: 60, y: 10, z: 50 },
        { x: 60, y: 35, z: 50 },
        { x: 0, y: 30, z: 0 },
      ],
      // Drone 3: Another route
      [
        { x: 0, y: 30, z: 0 },
        { x: 60, y: 35, z: -50 },
        { x: 60, y: 10, z: -50 },
        { x: 60, y: 35, z: -50 },
        { x: 0, y: 30, z: 0 },
      ],
      // Drone 4: Fourth route
      [
        { x: 0, y: 30, z: 0 },
        { x: -60, y: 35, z: 50 },
        { x: -60, y: 10, z: 50 },
        { x: -60, y: 35, z: 50 },
        { x: 0, y: 30, z: 0 },
      ],
      // Drone 5: Cross pattern
      [
        { x: 0, y: 30, z: 0 },
        { x: 60, y: 35, z: 0 },
        { x: 60, y: 10, z: 0 },
        { x: 60, y: 35, z: 0 },
        { x: 0, y: 30, z: 0 },
      ],
    ];
  }, []);

  const droneColors = ["#00ffff", "#ff00ff", "#ffff00", "#00ff00", "#ff6600"];

  return (
    <>
      {/* Lighting */}
      <ambientLight intensity={0.3} />
      <directionalLight
        position={[100, 100, 50]}
        intensity={0.6}
        castShadow
        shadow-mapSize-width={2048}
        shadow-mapSize-height={2048}
        shadow-camera-left={-150}
        shadow-camera-right={150}
        shadow-camera-top={150}
        shadow-camera-bottom={-150}
      />
      <hemisphereLight
        skyColor="#4a5a7a"
        groundColor="#1a1a2a"
        intensity={0.4}
      />

      {/* Scene elements */}
      <CityGround />
      <Streets />
      <CityParticles />

      {/* Buildings */}
      {buildings.map((building, i) => (
        <Building
          key={i}
          position={building.pos}
          width={building.w}
          depth={building.d}
          height={building.h}
          color={building.color}
        />
      ))}

      {/* Central distribution hub */}
      <mesh position={[0, 1, 0]} castShadow>
        <cylinderGeometry args={[12, 15, 2, 8]} />
        <meshStandardMaterial
          color="#ff6600"
          emissive="#ff6600"
          emissiveIntensity={0.5}
          metalness={0.7}
          roughness={0.3}
        />
      </mesh>
      <pointLight position={[0, 3, 0]} color="#ff6600" intensity={3} distance={30} />

      {/* Drones */}
      {droneRoutes.map((route, i) => (
        <DeliveryDrone
          key={i}
          route={route}
          delay={i * 2}
          color={droneColors[i % droneColors.length]}
          droneId={i}
        />
      ))}

      {/* Atmosphere */}
      <fog attach="fog" args={["#1a1a2a", 80, 250]} />
    </>
  );
}
