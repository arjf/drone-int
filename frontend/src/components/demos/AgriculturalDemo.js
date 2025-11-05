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

// Particle system for motion trail
function ParticleTrail({ dronePosition }) {
  const particlesRef = useRef();
  const particleCount = 50;

  const particles = useMemo(() => {
    const positions = new Float32Array(particleCount * 3);
    const velocities = new Float32Array(particleCount * 3);
    const lifetimes = new Float32Array(particleCount);

    for (let i = 0; i < particleCount; i++) {
      positions[i * 3] = 0;
      positions[i * 3 + 1] = 0;
      positions[i * 3 + 2] = 0;
      velocities[i * 3] = 0;
      velocities[i * 3 + 1] = -0.5;
      velocities[i * 3 + 2] = 0;
      lifetimes[i] = Math.random();
    }

    return { positions, velocities, lifetimes };
  }, []);

  useFrame(() => {
    if (!particlesRef.current || !dronePosition) return;

    const positions = particlesRef.current.geometry.attributes.position.array;

    for (let i = 0; i < particleCount; i++) {
      particles.lifetimes[i] -= 0.02;

      if (particles.lifetimes[i] <= 0) {
        // Reset particle at drone position
        positions[i * 3] = dronePosition.x + (Math.random() - 0.5) * 2;
        positions[i * 3 + 1] = dronePosition.y - 1;
        positions[i * 3 + 2] = dronePosition.z + (Math.random() - 0.5) * 2;
        particles.lifetimes[i] = 1.0;
      } else {
        // Update particle position
        positions[i * 3 + 1] += particles.velocities[i * 3 + 1];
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
        color="#90EE90"
        transparent
        opacity={0.6}
        sizeAttenuation
      />
    </points>
  );
}

// Animated field grid
function Field() {
  const fieldRef = useRef();

  useFrame(({ clock }) => {
    if (fieldRef.current) {
      const time = clock.getElapsedTime();
      // Subtle wave animation
      fieldRef.current.material.uniforms.time.value = time;
    }
  });

  const fieldMaterial = useMemo(() => {
    return new THREE.ShaderMaterial({
      uniforms: {
        time: { value: 0 },
        color1: { value: new THREE.Color("#1a4d1a") },
        color2: { value: new THREE.Color("#2d6b2d") },
      },
      vertexShader: `
        uniform float time;
        varying vec2 vUv;
        varying float vElevation;

        void main() {
          vUv = uv;
          vec3 pos = position;

          // Subtle wave pattern
          float wave = sin(pos.x * 0.5 + time * 0.5) * cos(pos.y * 0.5 + time * 0.3) * 0.2;
          pos.z += wave;
          vElevation = wave;

          gl_Position = projectionMatrix * modelViewMatrix * vec4(pos, 1.0);
        }
      `,
      fragmentShader: `
        uniform vec3 color1;
        uniform vec3 color2;
        varying vec2 vUv;
        varying float vElevation;

        void main() {
          vec3 color = mix(color1, color2, vElevation * 2.0 + 0.5);

          // Add grid lines
          float gridX = step(0.95, fract(vUv.x * 20.0));
          float gridY = step(0.95, fract(vUv.y * 20.0));
          float grid = gridX + gridY;

          color = mix(color, vec3(0.3, 0.5, 0.3), grid * 0.3);

          gl_FragColor = vec4(color, 1.0);
        }
      `,
    });
  }, []);

  return (
    <mesh
      ref={fieldRef}
      rotation={[-Math.PI / 2, 0, 0]}
      position={[0, -0.5, 0]}
      receiveShadow
    >
      <planeGeometry args={[200, 200, 32, 32]} />
      <primitive object={fieldMaterial} attach="material" />
    </mesh>
  );
}

// Main animated drone following a path
function AnimatedDrone() {
  const droneRef = useRef();
  const dronePosition = useRef(new THREE.Vector3());

  useFrame(({ clock }) => {
    if (!droneRef.current) return;

    const time = clock.getElapsedTime() * 0.3;

    // Smooth figure-8 path
    const scale = 40;
    const x = Math.sin(time) * scale;
    const z = Math.sin(time * 2) * scale * 0.5;
    const y = 15 + Math.sin(time * 0.5) * 3;

    droneRef.current.position.set(x, y, z);
    dronePosition.current.set(x, y, z);

    // Calculate direction for rotation
    const prevX = Math.sin(time - 0.01) * scale;
    const prevZ = Math.sin((time - 0.01) * 2) * scale * 0.5;

    const direction = new THREE.Vector3(
      x - prevX,
      0,
      z - prevZ
    ).normalize();

    if (direction.length() > 0) {
      const angle = Math.atan2(direction.x, direction.z);
      droneRef.current.rotation.y = -angle + Math.PI / 2;

      // Slight banking on turns
      const turnRate = Math.abs(Math.sin(time * 2) * 2);
      droneRef.current.rotation.z = Math.sin(time) * turnRate * 0.2;
    }
  });

  return (
    <>
      <group ref={droneRef}>
        <DroneModel scale={0.15} />
        {/* Subtle glow */}
        <pointLight color="#90EE90" intensity={0.5} distance={10} />
      </group>
      <ParticleTrail dronePosition={dronePosition.current} />
    </>
  );
}

// Decorative crops/plants
function Crops() {
  const crops = useMemo(() => {
    const cropArray = [];
    const count = 100;

    for (let i = 0; i < count; i++) {
      cropArray.push({
        position: [
          (Math.random() - 0.5) * 180,
          -0.5,
          (Math.random() - 0.5) * 180,
        ],
        scale: 0.5 + Math.random() * 0.5,
        rotation: Math.random() * Math.PI * 2,
      });
    }

    return cropArray;
  }, []);

  return (
    <group>
      {crops.map((crop, i) => (
        <mesh
          key={i}
          position={crop.position}
          rotation={[0, crop.rotation, 0]}
          scale={crop.scale}
        >
          <coneGeometry args={[0.5, 2, 4]} />
          <meshStandardMaterial color="#2d8b2d" />
        </mesh>
      ))}
    </group>
  );
}

export default function AgriculturalDemo() {
  return (
    <>
      {/* Lighting */}
      <ambientLight intensity={0.4} />
      <directionalLight
        position={[50, 50, 25]}
        intensity={1.0}
        castShadow
        shadow-mapSize-width={2048}
        shadow-mapSize-height={2048}
      />
      <hemisphereLight
        skyColor="#87CEEB"
        groundColor="#2d6b2d"
        intensity={0.6}
      />

      {/* Scene elements */}
      <Field />
      <Crops />
      <AnimatedDrone />

      {/* Sky color hint */}
      <fog attach="fog" args={["#87CEEB", 50, 200]} />
    </>
  );
}
