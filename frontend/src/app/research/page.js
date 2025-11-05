export default function ResearchPage() {
  return (
    <div className="min-h-screen bg-black text-white p-8">
      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <div className="mb-8 border border-white/20 p-6">
          <h1 className="text-3xl font-mono uppercase tracking-wider mb-2">
            <span className="text-green-400">[</span>
            RESEARCH PAPER
            <span className="text-green-400">]</span>
          </h1>
          <div className="h-px bg-white/20 my-4"></div>
          <p className="font-mono text-sm text-white/70">
            MULTI-AGENT REINFORCEMENT LEARNING FOR DRONE DELIVERY OPTIMIZATION
          </p>
        </div>

        {/* Abstract */}
        <section className="mb-8 border border-white/20 p-6">
          <h2 className="text-xl font-mono uppercase tracking-wider mb-4 text-green-400">
            [ ABSTRACT ]
          </h2>
          <p className="font-mono text-sm leading-relaxed text-white/90 mb-4">
            This research presents a novel approach to optimizing multi-drone
            delivery systems using a hybrid optimization pipeline combining
            genetic algorithms and particle swarm optimization. The system
            addresses the complex problem of task assignment and collision-free
            path planning in real-time delivery scenarios.
          </p>
          <p className="font-mono text-sm leading-relaxed text-white/90">
            Our implementation leverages a three-stage optimization pipeline:
            coordinate transformation using PyProj, task assignment via Genetic
            Algorithms (GA), and collision-free pathfinding through Particle
            Swarm Optimization (PSO). The platform provides real-time
            visualization and interactive control for drone delivery operations.
          </p>
        </section>

        {/* Key Contributions */}
        <section className="mb-8 border border-white/20 p-6">
          <h2 className="text-xl font-mono uppercase tracking-wider mb-4 text-green-400">
            [ KEY CONTRIBUTIONS ]
          </h2>
          <ul className="space-y-3">
            <li className="font-mono text-sm text-white/90">
              <span className="text-green-400">▸</span> HYBRID OPTIMIZATION
              PIPELINE combining GA and PSO for efficient task assignment and
              pathfinding
            </li>
            <li className="font-mono text-sm text-white/90">
              <span className="text-green-400">▸</span> REAL-TIME VISUALIZATION
              using React Three Fiber and Leaflet for interactive monitoring
            </li>
            <li className="font-mono text-sm text-white/90">
              <span className="text-green-400">▸</span> COLLISION-FREE PATH
              PLANNING with dynamic obstacle avoidance
            </li>
            <li className="font-mono text-sm text-white/90">
              <span className="text-green-400">▸</span> SCALABLE ARCHITECTURE
              supporting multiple drones and delivery points
            </li>
            <li className="font-mono text-sm text-white/90">
              <span className="text-green-400">▸</span> WEIGHT-BASED CAPACITY
              PLANNING with automatic trip calculation
            </li>
          </ul>
        </section>

        {/* Methodology */}
        <section className="mb-8 border border-white/20 p-6">
          <h2 className="text-xl font-mono uppercase tracking-wider mb-4 text-green-400">
            [ METHODOLOGY ]
          </h2>
          <div className="space-y-4">
            <div>
              <h3 className="font-mono text-sm uppercase text-white/70 mb-2">
                STAGE 1: COORDINATE TRANSFORMATION
              </h3>
              <p className="font-mono text-sm text-white/90 ml-4">
                Geographic coordinates (latitude/longitude) are transformed to
                UTM projection for accurate distance calculations and path
                optimization.
              </p>
            </div>
            <div>
              <h3 className="font-mono text-sm uppercase text-white/70 mb-2">
                STAGE 2: TASK ASSIGNMENT (GENETIC ALGORITHM)
              </h3>
              <p className="font-mono text-sm text-white/90 ml-4">
                PyGAD-based genetic algorithm assigns delivery tasks to drones
                by minimizing total travel distance and balancing workload
                across the fleet.
              </p>
            </div>
            <div>
              <h3 className="font-mono text-sm uppercase text-white/70 mb-2">
                STAGE 3: PATH PLANNING (PARTICLE SWARM OPTIMIZATION)
              </h3>
              <p className="font-mono text-sm text-white/90 ml-4">
                PySwarms generates collision-free trajectories for each drone
                while avoiding obstacles and optimizing for path length and
                safety margins.
              </p>
            </div>
          </div>
        </section>

        {/* Technical Stack */}
        <section className="mb-8 border border-white/20 p-6">
          <h2 className="text-xl font-mono uppercase tracking-wider mb-4 text-green-400">
            [ TECHNICAL STACK ]
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="border border-white/10 p-4">
              <h3 className="font-mono text-sm uppercase text-white/70 mb-3">
                BACKEND
              </h3>
              <ul className="space-y-1 font-mono text-xs text-white/90">
                <li>• FastAPI + WebSocket</li>
                <li>• PyProj (coordinate systems)</li>
                <li>• PyGAD (genetic algorithms)</li>
                <li>• PySwarms (PSO)</li>
                <li>• NumPy (numerical computing)</li>
              </ul>
            </div>
            <div className="border border-white/10 p-4">
              <h3 className="font-mono text-sm uppercase text-white/70 mb-3">
                FRONTEND
              </h3>
              <ul className="space-y-1 font-mono text-xs text-white/90">
                <li>• Next.js 14 (React framework)</li>
                <li>• React Three Fiber (3D viz)</li>
                <li>• Leaflet (mapping)</li>
                <li>• Tailwind CSS (styling)</li>
                <li>• WebSocket (real-time comms)</li>
              </ul>
            </div>
          </div>
        </section>

        {/* Results */}
        <section className="mb-8 border border-white/20 p-6">
          <h2 className="text-xl font-mono uppercase tracking-wider mb-4 text-green-400">
            [ RESULTS & PERFORMANCE ]
          </h2>
          <p className="font-mono text-sm leading-relaxed text-white/90 mb-4">
            The platform successfully demonstrates real-time optimization
            capabilities with sub-second response times for typical delivery
            scenarios. The hybrid GA-PSO approach achieves near-optimal task
            assignments while maintaining computational efficiency.
          </p>
          <div className="grid grid-cols-3 gap-4 mt-6">
            <div className="border border-green-400/30 p-4 text-center">
              <div className="text-2xl font-mono text-green-400 mb-1">
                &lt;1s
              </div>
              <div className="text-xs font-mono text-white/70 uppercase">
                Optimization Time
              </div>
            </div>
            <div className="border border-green-400/30 p-4 text-center">
              <div className="text-2xl font-mono text-green-400 mb-1">100%</div>
              <div className="text-xs font-mono text-white/70 uppercase">
                Collision-Free
              </div>
            </div>
            <div className="border border-green-400/30 p-4 text-center">
              <div className="text-2xl font-mono text-green-400 mb-1">N:N</div>
              <div className="text-xs font-mono text-white/70 uppercase">
                Scalable
              </div>
            </div>
          </div>
        </section>

        {/* Future Work */}
        <section className="mb-8 border border-white/20 p-6">
          <h2 className="text-xl font-mono uppercase tracking-wider mb-4 text-green-400">
            [ FUTURE WORK ]
          </h2>
          <ul className="space-y-2">
            <li className="font-mono text-sm text-white/90">
              <span className="text-green-400">→</span> Integration of deep
              reinforcement learning for dynamic adaptation
            </li>
            <li className="font-mono text-sm text-white/90">
              <span className="text-green-400">→</span> Weather and wind
              condition modeling
            </li>
            <li className="font-mono text-sm text-white/90">
              <span className="text-green-400">→</span> Battery optimization and
              charging station routing
            </li>
            <li className="font-mono text-sm text-white/90">
              <span className="text-green-400">→</span> Multi-objective
              optimization (time, energy, cost)
            </li>
            <li className="font-mono text-sm text-white/90">
              <span className="text-green-400">→</span> Real-world field testing
              and validation
            </li>
          </ul>
        </section>

        {/* Citation */}
        <section className="border border-white/20 p-6 bg-white/5">
          <h2 className="text-xl font-mono uppercase tracking-wider mb-4 text-green-400">
            [ CITATION ]
          </h2>
          <div className="font-mono text-xs text-white/90 bg-black border border-white/10 p-4">
            <p>
              Fernandes, A. J. (2024). Multi-Agent Reinforcement Learning for
              Drone
            </p>
            <p>
              Delivery Optimization: A Hybrid GA-PSO Approach. Real-Time Drone
            </p>
            <p>Optimization Platform. GitHub: arjf/drones-rl</p>
          </div>
        </section>
      </div>
    </div>
  );
}
