export default function AboutPage() {
  return (
    <div className="min-h-screen bg-black text-white p-8">
      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <div className="mb-8 border border-white/20 p-6">
          <h1 className="text-3xl font-mono uppercase tracking-wider mb-2">
            <span className="text-green-400">[</span>
            ABOUT
            <span className="text-green-400">]</span>
          </h1>
          <div className="h-px bg-white/20 my-4"></div>
          <p className="font-mono text-sm text-white/70">
            REAL-TIME DRONE OPTIMIZATION PLATFORM
          </p>
        </div>

        {/* Project Overview */}
        <section className="mb-8 border border-white/20 p-6">
          <h2 className="text-xl font-mono uppercase tracking-wider mb-4 text-green-400">
            [ PROJECT OVERVIEW ]
          </h2>
          <p className="font-mono text-sm leading-relaxed text-white/90 mb-4">
            This platform demonstrates a cutting-edge approach to multi-agent
            drone delivery optimization using reinforcement learning and swarm
            intelligence algorithms. The system provides real-time visualization
            and control for complex drone operations.
          </p>
          <p className="font-mono text-sm leading-relaxed text-white/90">
            Built with modern web technologies and Python-based optimization
            libraries, this research project showcases the practical
            implementation of genetic algorithms and particle swarm optimization
            for solving real-world logistics challenges.
          </p>
        </section>

        {/* Author Section */}
        <section className="mb-8 border border-white/20 p-6">
          <h2 className="text-xl font-mono uppercase tracking-wider mb-4 text-green-400">
            [ AUTHOR ]
          </h2>
          <div className="border border-green-400/30 p-6 bg-green-400/5">
            <div className="mb-4">
              <div className="font-mono text-sm text-white/70 mb-1">NAME:</div>
              <div className="font-mono text-lg text-white">
                Arnav Joshua Fernandes
              </div>
            </div>
            <div className="mb-4">
              <div className="font-mono text-sm text-white/70 mb-1">ROLE:</div>
              <div className="font-mono text-lg text-white">
                Research Engineer & Developer
              </div>
            </div>
            <div>
              <div className="font-mono text-sm text-white/70 mb-2">
                CONTACT & SOURCE:
              </div>
              <a
                href="https://github.com/arjf/drones-rl"
                target="_blank"
                rel="noopener noreferrer"
                className="inline-block font-mono text-sm text-green-400 hover:text-green-300 border border-green-400/50 px-4 py-2 hover:bg-green-400/10 transition-all"
              >
                <span className="mr-2">▸</span>
                GITHUB.COM/ARJF/DRONES-RL
              </a>
            </div>
          </div>
        </section>

        {/* Features */}
        <section className="mb-8 border border-white/20 p-6">
          <h2 className="text-xl font-mono uppercase tracking-wider mb-4 text-green-400">
            [ KEY FEATURES ]
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="border border-white/10 p-4">
              <h3 className="font-mono text-sm uppercase text-green-400 mb-2">
                ◆ INTERACTIVE MAPPING
              </h3>
              <p className="font-mono text-xs text-white/80">
                Click-to-place interface for defining pickup and drop-off
                locations with real-time coordinate tracking
              </p>
            </div>
            <div className="border border-white/10 p-4">
              <h3 className="font-mono text-sm uppercase text-green-400 mb-2">
                ◆ 3D VISUALIZATION
              </h3>
              <p className="font-mono text-xs text-white/80">
                Real-time 3D rendering of drone trajectories and paths using
                React Three Fiber
              </p>
            </div>
            <div className="border border-white/10 p-4">
              <h3 className="font-mono text-sm uppercase text-green-400 mb-2">
                ◆ HYBRID OPTIMIZATION
              </h3>
              <p className="font-mono text-xs text-white/80">
                Combined genetic algorithm and particle swarm optimization for
                efficient task assignment
              </p>
            </div>
            <div className="border border-white/10 p-4">
              <h3 className="font-mono text-sm uppercase text-green-400 mb-2">
                ◆ CAPACITY PLANNING
              </h3>
              <p className="font-mono text-xs text-white/80">
                Automatic calculation of required trips based on deliverable
                weight and drone capacity
              </p>
            </div>
          </div>
        </section>

        {/* Technology Stack */}
        <section className="mb-8 border border-white/20 p-6">
          <h2 className="text-xl font-mono uppercase tracking-wider mb-4 text-green-400">
            [ TECHNOLOGY STACK ]
          </h2>
          <div className="space-y-4">
            <div>
              <h3 className="font-mono text-sm uppercase text-white/70 mb-2">
                FRONTEND
              </h3>
              <div className="flex flex-wrap gap-2 ml-4">
                <span className="font-mono text-xs border border-white/20 px-3 py-1 text-white/90">
                  Next.js 14
                </span>
                <span className="font-mono text-xs border border-white/20 px-3 py-1 text-white/90">
                  React
                </span>
                <span className="font-mono text-xs border border-white/20 px-3 py-1 text-white/90">
                  React Three Fiber
                </span>
                <span className="font-mono text-xs border border-white/20 px-3 py-1 text-white/90">
                  Leaflet
                </span>
                <span className="font-mono text-xs border border-white/20 px-3 py-1 text-white/90">
                  Tailwind CSS
                </span>
              </div>
            </div>
            <div>
              <h3 className="font-mono text-sm uppercase text-white/70 mb-2">
                BACKEND
              </h3>
              <div className="flex flex-wrap gap-2 ml-4">
                <span className="font-mono text-xs border border-white/20 px-3 py-1 text-white/90">
                  FastAPI
                </span>
                <span className="font-mono text-xs border border-white/20 px-3 py-1 text-white/90">
                  PyProj
                </span>
                <span className="font-mono text-xs border border-white/20 px-3 py-1 text-white/90">
                  PyGAD
                </span>
                <span className="font-mono text-xs border border-white/20 px-3 py-1 text-white/90">
                  PySwarms
                </span>
                <span className="font-mono text-xs border border-white/20 px-3 py-1 text-white/90">
                  NumPy
                </span>
              </div>
            </div>
          </div>
        </section>

        {/* License & Acknowledgments */}
        <section className="border border-white/20 p-6 bg-white/5">
          <h2 className="text-xl font-mono uppercase tracking-wider mb-4 text-green-400">
            [ ACKNOWLEDGMENTS ]
          </h2>
          <p className="font-mono text-sm leading-relaxed text-white/90 mb-4">
            This project was developed as a research initiative exploring the
            intersection of multi-agent systems, reinforcement learning, and
            real-world logistics optimization.
          </p>
          <p className="font-mono text-xs text-white/70">
            Built with open-source technologies. Special thanks to the
            contributors of PyGAD, PySwarms, FastAPI, Next.js, and the broader
            open-source community.
          </p>
        </section>
      </div>
    </div>
  );
}
