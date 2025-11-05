"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

export default function NavBar() {
  const pathname = usePathname();

  const isActive = (path) => pathname === path;

  return (
    <nav className="bg-black border-b border-white/20">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Logo */}
          <Link href="/" className="flex items-center space-x-2 group">
            <div className="text-white font-mono text-xl tracking-wider hover:text-green-400 transition-colors">
              <span className="text-green-400">[</span>
              <span className="font-bold">DRONE-RL</span>
              <span className="text-green-400">]</span>
            </div>
          </Link>

          {/* Navigation Links */}
          <div className="flex space-x-1">
            <Link
              href="/"
              className={`px-4 py-2 font-mono text-sm uppercase tracking-wider transition-all ${
                isActive("/")
                  ? "text-green-400 border border-green-400/50 bg-green-400/10"
                  : "text-white hover:text-green-400 hover:border hover:border-green-400/30"
              }`}
            >
              [HOME]
            </Link>
            <Link
              href="/demos"
              className={`px-4 py-2 font-mono text-sm uppercase tracking-wider transition-all ${
                isActive("/demos")
                  ? "text-green-400 border border-green-400/50 bg-green-400/10"
                  : "text-white hover:text-green-400 hover:border hover:border-green-400/30"
              }`}
            >
              [DEMOS]
            </Link>
            <Link
              href="/research"
              className={`px-4 py-2 font-mono text-sm uppercase tracking-wider transition-all ${
                isActive("/research")
                  ? "text-green-400 border border-green-400/50 bg-green-400/10"
                  : "text-white hover:text-green-400 hover:border hover:border-green-400/30"
              }`}
            >
              [RESEARCH]
            </Link>
            <Link
              href="/about"
              className={`px-4 py-2 font-mono text-sm uppercase tracking-wider transition-all ${
                isActive("/about")
                  ? "text-green-400 border border-green-400/50 bg-green-400/10"
                  : "text-white hover:text-green-400 hover:border hover:border-green-400/30"
              }`}
            >
              [ABOUT]
            </Link>
          </div>
        </div>
      </div>
    </nav>
  );
}
