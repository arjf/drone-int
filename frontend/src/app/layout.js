import "./globals.css";
import NavBar from "@/components/NavBar";

export const metadata = {
  title: "Optimized Drone Delivery using MARL",
  description: "Real-time drone delivery optimization and pathfinding",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en" className="bg-black">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link
          rel="preconnect"
          href="https://fonts.gstatic.com"
          crossOrigin="anonymous"
        />
      </head>
      <body className="bg-black text-white font-mono antialiased">
        <NavBar />
        {children}
      </body>
    </html>
  );
}
