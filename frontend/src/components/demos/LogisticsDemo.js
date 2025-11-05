"use client";

import { useRef, useMemo } from "react";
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

// Abstract hub structure
function Hub({ position, color, label }) {
  const hubRef = useRef();

  useFrame(({ clock }) => {
    if (hubRef.current) {
      const time = clock.getElapsedTime();
      // Subtle pulsing glow
      hubRef.current.children[1].material.opacity =
        0.3 + Math.sin(time * 2) * 0.1;
    }
  });

  return (
    <group ref={hubRef} position={position}>
      {/* Main hub platform */}
      <mesh position={[0, 0, 0]} castShadow>
        <cylinderGeometry args={[8, 10, 2, 6]} />
        <meshStandardMaterial color={color} metalness={0.8} roughness={0.2} />
      </mesh>

      {/* Glow ring */}
      <mesh position={[0, 1.5, 0]}>
        <torusGeometry args={[9, 0.5, 8, 16]} />
        <meshBasicMaterial color={color} transparent opacity={0.3} />
      </mesh>

      {/* Central column */}
      <mesh position={[0, 5, 0]}>
        <cylinderGeometry args={[1.5, 2, 8, 8]} />
        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={0.5}
          metalness={0.9}
          roughness={0.1}
        />
      </mesh>

      {/* Top beacon */}
      <mesh position={[0, 10, 0]}>
        <sphereGeometry args={[2, 16, 16]} />
        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={1.0}
          transparent
          opacity={0.8}
        />
      </mesh>

      {/* Point light */}
      <pointLight
        color={color}
        intensity={2}
        distance={30}
        position={[0, 10, 0]}
      />
    </group>
  );
}

// Animated package/box
function Package({ droneRef, isAttached }) {
  const packageRef = useRef();

  useFrame(() => {
    if (!packageRef.current || !droneRef.current || !isAttached) return;

    // Follow drone position
    const dronePos = droneRef.current.position;
    packageRef.current.position.set(dronePos.x, dronePos.y - 3, dronePos.z);
    packageRef.current.rotation.y = droneRef.current.rotation.y;

    // Slight swing
    packageRef.current.rotation.x = Math.sin(Date.now() * 0.003) * 0.1;
  });

  return (
    <group ref={packageRef}>
      <mesh castShadow>
        <boxGeometry args={[3, 3, 3]} />
        <meshStandardMaterial color="#8B4513" metalness={0.2} roughness={0.8} />
      </mesh>
      {/* Package details - tape stripes */}
      <mesh position={[0, 0, 1.51]}>
        <planeGeometry args={[3, 0.5]} />
        <meshBasicMaterial color="#D2691E" />
      </mesh>
      <mesh position={[0, 0, -1.51]} rotation={[0, Math.PI, 0]}>
        <planeGeometry args={[3, 0.5]} />
        <meshBasicMaterial color="#D2691E" />
      </mesh>
      {/* Connecting line to drone */}
      {isAttached && (
        <mesh position={[0, 1.5, 0]}>
          <cylinderGeometry args={[0.1, 0.1, 3, 8]} />
          <meshBasicMaterial color="#333333" transparent opacity={0.5} />
        </mesh>
      )}
    </group>
  );
}

// Drone that travels between hubs
function LogisticsDrone({ startHub, endHub, delay = 0, color }) {
  const droneRef = useRef();
  const packageRef = useRef();
  const phaseRef = useRef(0); // 0: to endHub, 1: return to startHub

  useFrame(({ clock }) => {
    if (!droneRef.current) return;

    const time = (clock.getElapsedTime() + delay) * 0.2;
    const progress = (Math.sin(time) + 1) / 2; // 0 to 1 oscillation

    // Determine current phase
    const localProgress = time % (Math.PI * 2);
    const currentPhase = localProgress < Math.PI ? 0 : 1;
    phaseRef.current = currentPhase;

    // Calculate positions
    const start = currentPhase === 0 ? startHub : endHub;
    const end = currentPhase === 0 ? endHub : startHub;

    // Smooth movement along arc
    const x = THREE.MathUtils.lerp(start[0], end[0], progress);
    const z = THREE.MathUtils.lerp(start[2], end[2], progress);

    // Arc height (higher in the middle of journey)
    const arcHeight = Math.sin(progress * Math.PI) * 20;
    const y = 15 + arcHeight;

    droneRef.current.position.set(x, y, z);

    // Rotation to face direction
    const direction = new THREE.Vector3(
      end[0] - start[0],
      0,
      end[2] - start[2],
    ).normalize();

    if (direction.length() > 0) {
      const angle = Math.atan2(direction.x, direction.z);
      droneRef.current.rotation.y = -angle + Math.PI / 2;

      // Banking on turns
      droneRef.current.rotation.z = direction.x * 0.3;
    }
  });

  const hasPackage = phaseRef.current === 0;

  return (
    <>
      <group ref={droneRef}>
        <DroneModel scale={0.12} />
        <pointLight color={color} intensity={0.8} distance={15} />
      </group>
      <Package droneRef={droneRef} isAttached={hasPackage} />
    </>
  );
}

// Ground platform
function Ground() {
  return (
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -1, 0]} receiveShadow>
      <planeGeometry args={[300, 300]} />
      <meshStandardMaterial color="#1a1a1a" metalness={0.5} roughness={0.5} />
    </mesh>
  );
}

// Grid on ground
function GridFloor() {
  return (
    <gridHelper
      args={[300, 30, "#00ff00", "#003300"]}
      position={[0, -0.5, 0]}
    />
  );
}

// Connection lines between hubs
function ConnectionLines() {
  const points = useMemo(() => {
    const hub1Pos = new THREE.Vector3(-50, 1, -30);
    const hub2Pos = new THREE.Vector3(50, 1, 30);
    const curve = new THREE.QuadraticBezierCurve3(
      hub1Pos,
      new THREE.Vector3(0, 20, 0),
      hub2Pos,
    );
    return curve.getPoints(50);
  }, []);

  const lineGeometry = useMemo(() => {
    return new THREE.BufferGeometry().setFromPoints(points);
  }, [points]);

  return (
    <line geometry={lineGeometry}>
      <lineBasicMaterial
        color="#00ff00"
        transparent
        opacity={0.3}
        linewidth={2}
      />
    </line>
  );
}

// Floating data particles between hubs
function DataParticles() {
  const particlesRef = useRef();
  const particleCount = 30;

  const particles = useMemo(() => {
    const positions = new Float32Array(particleCount * 3);
    const speeds = new Float32Array(particleCount);

    for (let i = 0; i < particleCount; i++) {
      const t = i / particleCount;
      positions[i * 3] = THREE.MathUtils.lerp(-50, 50, t);
      positions[i * 3 + 1] = 10 + Math.random() * 20;
      positions[i * 3 + 2] = THREE.MathUtils.lerp(-30, 30, t);
      speeds[i] = 0.5 + Math.random() * 0.5;
    }

    return { positions, speeds };
  }, []);

  useFrame(() => {
    if (!particlesRef.current) return;

    const positions = particlesRef.current.geometry.attributes.position.array;

    for (let i = 0; i < particleCount; i++) {
      positions[i * 3] += particles.speeds[i] * 0.1;
      positions[i * 3 + 1] += Math.sin(Date.now() * 0.001 + i) * 0.05;

      // Reset if out of bounds
      if (positions[i * 3] > 60) {
        positions[i * 3] = -60;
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
        size={0.8}
        color="#00ff00"
        transparent
        opacity={0.6}
        sizeAttenuation
      />
    </points>
  );
}

export default function LogisticsDemo() {
  const hub1Position = [-50, 0, -30];
  const hub2Position = [50, 0, 30];

  return (
    <>
      {/* Lighting */}
      <ambientLight intensity={0.3} />
      <directionalLight
        position={[50, 80, 30]}
        intensity={0.8}
        castShadow
        shadow-mapSize-width={2048}
        shadow-mapSize-height={2048}
      />
      <pointLight position={[0, 50, 0]} intensity={0.5} color="#00ff00" />

      {/* Scene elements */}
      <Ground />
      <GridFloor />
      <ConnectionLines />
      <DataParticles />

      {/* Hubs */}
      <Hub position={hub1Position} color="#00ffff" label="HUB A" />
      <Hub position={hub2Position} color="#ff00ff" label="HUB B" />

      {/* Drones */}
      <LogisticsDrone
        startHub={hub1Position}
        endHub={hub2Position}
        delay={0}
        color="#00ffff"
      />
      <LogisticsDrone
        startHub={hub2Position}
        endHub={hub1Position}
        delay={Math.PI}
        color="#ff00ff"
      />

      {/* Atmosphere */}
      <fog attach="fog" args={["#000000", 100, 300]} />
    </>
  );
}
