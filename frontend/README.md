# Multi-Agent Drone Optimization Frontend

Next.js-based frontend for real-time drone task allocation and pathfinding visualization.

## Overview

This interactive web application provides a dual-interface system for defining drone missions and visualizing optimization results:

- **Left Panel**: Interactive Leaflet.js map for placing depot, task, and obstacle markers
- **Right Panel**: Real-time 3D visualization using React Three Fiber showing animated drone paths

## Features

- 🗺️ **Interactive Map Interface**: Click-based placement of mission elements
- 🚁 **3D Drone Visualization**: Real-time animated paths in Three.js
- 🔄 **WebSocket Communication**: Live updates from optimization backend
- 🎨 **Modern UI**: Tailwind CSS with dark theme
- ⚡ **Real-time Updates**: Instant visualization of optimization results

## Technology Stack

- **Framework**: Next.js 14 (React 18)
- **Map**: Leaflet.js + react-leaflet
- **3D Graphics**: React Three Fiber + Three.js + Drei
- **Styling**: Tailwind CSS
- **State Management**: React Hooks + Zustand (optional)
- **Communication**: WebSocket API

## Prerequisites

- Node.js 18.x or higher
- npm or yarn
- Backend server running on `http://localhost:8000`

## Installation

### 1. Navigate to Frontend Directory

```bash
cd frontend
```

### 2. Install Dependencies

Using npm:
```bash
npm install
```

Using yarn:
```bash
yarn install
```

### 3. Environment Setup (Optional)

Create a `.env.local` file if you need to configure the WebSocket URL:

```env
NEXT_PUBLIC_WS_URL=ws://localhost:8000/ws/optimize
```

## Running the Application

### Development Mode

```bash
npm run dev
```

The application will start on `http://localhost:3000`

### Production Build

```bash
npm run build
npm start
```

## Usage Guide

### Step 1: Place Markers on Map

1. **Select Placement Mode**: Click one of the three mode buttons
   - 🏠 **Depot**: Drone starting location (only one allowed)
   - 📦 **Task**: Delivery/task locations (multiple allowed)
   - 🚫 **Obstacle**: No-fly zones with radius (multiple allowed)

2. **Click on Map**: Click anywhere on the Leaflet map to place markers

3. **Remove Markers**: Click the ✕ button next to any marker in the pin list

### Step 2: Run Simulation

1. Ensure at least one depot and one task are placed
2. Click the **"🚀 Run Simulation"** button
3. Watch the status indicator change to "Optimizing..."

### Step 3: View Results

- The 3D visualization panel will automatically update with optimized paths
- Drones will animate along their calculated routes
- Each drone has a unique color matching its path line

### Controls

**Map Panel:**
- Click + Drag: Pan the map
- Scroll: Zoom in/out
- Click marker: View details

**3D Visualization Panel:**
- Left Click + Drag: Rotate camera
- Right Click + Drag: Pan camera
- Scroll: Zoom in/out
- The camera auto-frames all paths on load

## Project Structure

```
frontend/
├── src/
│   ├── app/
│   │   ├── page.js              # Main application page
│   │   ├── layout.js            # Root layout with metadata
│   │   └── globals.css          # Global styles + Tailwind
│   ├── components/
│   │   ├── MapComponent.js      # Leaflet map with pin placement
│   │   └── VisualizationComponent.js  # R3F 3D scene with drones
│   └── hooks/
│       └── useOptimizationSocket.js   # WebSocket connection hook
├── public/                      # Static assets
├── package.json                 # Dependencies
├── next.config.js              # Next.js configuration
├── tailwind.config.js          # Tailwind CSS configuration
├── postcss.config.js           # PostCSS configuration
└── README.md                   # This file
```

## Component Details

### MapComponent.js

Renders an interactive Leaflet map with:
- Custom colored markers for depot (blue), tasks (green), obstacles (red)
- Click event handling for pin placement
- Circle overlays for obstacle radius visualization
- Popup tooltips with coordinates

**Props:**
- `depotPin`: Depot location object
- `taskPins`: Array of task location objects
- `obstaclePins`: Array of obstacle objects with radius
- `onMapClick`: Callback for map click events
- `placementMode`: Current placement mode

### VisualizationComponent.js

Renders a 3D scene with React Three Fiber:
- Animated drone models following optimized paths
- Color-coded path lines
- Ground plane and grid
- Dynamic camera positioning
- Orbit controls for user interaction

**Props:**
- `paths`: Array of path objects from backend

**Path Object Format:**
```javascript
{
  agent_id: 0,
  task_id: 0,
  path: [[x, y, z], [x, y, z], ...]
}
```

### useOptimizationSocket.js

Custom React hook managing WebSocket connection:

**Returns:**
- `status`: Current status ('idle', 'processing', 'complete', 'error')
- `error`: Error message if any
- `runOptimization(payload)`: Function to send optimization request

**Usage:**
```javascript
const { status, error, runOptimization } = useOptimizationSocket(setCalculatedPaths);

// Send request
runOptimization({
  agents: [{ lat: 40.7128, lon: -74.0060 }],
  tasks: [{ lat: 40.7589, lon: -73.9851 }],
  obstacles: [{ lat: 40.7500, lon: -73.9900, radius: 50 }]
});
```

## Customization

### Change Default Map Center

Edit `MapComponent.js`:
```javascript
const defaultCenter = [40.7128, -74.006]; // [lat, lon]
const defaultZoom = 13;
```

### Adjust Animation Speed

Edit `VisualizationComponent.js`:
```javascript
const speed = 0.01; // Lower = slower, higher = faster
```

### Modify Drone Appearance

Edit the `Drone` component in `VisualizationComponent.js` to change colors, size, or shape.

### Add More Drone Colors

Edit the `droneColors` array in `VisualizationComponent.js`.

## Troubleshooting

### Map Not Rendering

**Issue**: Blank map area or loading indefinitely

**Solutions:**
- Ensure Leaflet CSS is imported correctly
- Check browser console for errors
- Verify dynamic import with `ssr: false` is used

### WebSocket Connection Failed

**Issue**: Error message "Connection error. Please check if the backend is running."

**Solutions:**
- Verify backend is running on `http://localhost:8000`
- Check WebSocket URL in `useOptimizationSocket.js`
- Look for CORS issues in browser console
- Ensure no firewall blocking port 8000

### 3D Scene Not Rendering

**Issue**: Black screen in visualization panel

**Solutions:**
- Check browser WebGL support: visit `https://get.webgl.org/`
- Update graphics drivers
- Try a different browser (Chrome/Firefox recommended)
- Check browser console for Three.js errors

### Markers Not Appearing

**Issue**: Clicking map doesn't place markers

**Solutions:**
- Verify placement mode is selected (check button highlighting)
- Check browser console for JavaScript errors
- Ensure `onMapClick` callback is properly connected

### Paths Not Animating

**Issue**: Drones don't move or paths don't show

**Solutions:**
- Verify `calculatedPaths` state is populated (check React DevTools)
- Ensure path data format matches expected structure
- Check for errors in browser console

## Performance Optimization

### Large Number of Tasks

- Reduce number of waypoints in backend PSO configuration
- Limit simultaneous animations
- Consider implementing path simplification

### Slow 3D Rendering

- Reduce polygon count in drone models
- Lower particle count in optimization
- Disable shadows if needed
- Use simpler materials

## Browser Compatibility

- ✅ Chrome 90+
- ✅ Firefox 88+
- ✅ Edge 90+
- ✅ Safari 14+ (may have WebGL limitations)
- ❌ Internet Explorer (not supported)

## Development Tips

### Hot Reload

Next.js supports hot module replacement. Save any file to see changes instantly.

### React DevTools

Install React DevTools browser extension to inspect component state and props.

### Console Logging

WebSocket messages are logged to console for debugging. Open browser DevTools (F12) to view.

### TypeScript Migration

To migrate to TypeScript:
1. Rename `.js` files to `.tsx`
2. Add `typescript` and `@types/*` packages
3. Create `tsconfig.json`
4. Add type definitions for props and state

## API Communication

### Request Format

The frontend sends this payload to the backend:

```json
{
  "agents": [
    {"lat": 40.7128, "lon": -74.0060}
  ],
  "tasks": [
    {"lat": 40.7589, "lon": -73.9851},
    {"lat": 40.7614, "lon": -73.9776}
  ],
  "obstacles": [
    {"lat": 40.7500, "lon": -73.9900, "radius": 50.0}
  ]
}
```

### Response Format

The backend returns:

```json
{
  "status": "complete",
  "data": {
    "paths": [
      {
        "agent_id": 0,
        "task_id": 0,
        "path": [[x1, y1, z1], [x2, y2, z2], ...]
      }
    ]
  }
}
```

## Future Enhancements

- [ ] Save/load mission configurations
- [ ] Export paths as JSON/CSV
- [ ] Multiple depot support
- [ ] Real-time path editing
- [ ] 3D obstacle visualization
- [ ] Path replay controls (play/pause/speed)
- [ ] Mission statistics panel
- [ ] Historical mission library

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

MIT License

## Support

For issues or questions:
1. Check this README
2. Review browser console for errors
3. Verify backend is running correctly
4. Check GitHub issues (if applicable)

---

**Built with ❤️ using Next.js, React Three Fiber, and Leaflet**