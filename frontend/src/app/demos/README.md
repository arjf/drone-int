# Demos Page

This directory contains the Demos page that showcases three looping, visual-only R3F (React Three Fiber) animation scenes demonstrating different drone application use cases.

## Overview

The Demos page provides interactive 3D visualizations of drone operations in three different scenarios:

1. **Agricultural Demo** - Precision farming surveillance
2. **Logistics Demo** - Inter-hub package transfer
3. **Retail Delivery Demo** - Urban last-mile delivery

## Features

- **Real-time 3D Rendering**: All scenes use React Three Fiber for smooth, performant animations
- **Interactive Controls**: OrbitControls allow users to rotate, zoom, and pan the camera
- **Looping Animations**: All drones follow continuous, seamless flight paths
- **Visual Effects**: Particle trails, glowing icons, and dynamic lighting enhance the experience
- **Tabbed Interface**: Easy switching between different demo scenarios
- **Responsive Design**: Adapts to different screen sizes

## Scene Details

### Agricultural Demo (`AgriculturalDemo.js`)
- Single stylized quadcopter
- Figure-8 flight pattern over green field
- Soft particle effect trailing the drone
- Animated terrain with wave effect
- Decorative crop/plant elements
- Natural daytime lighting

**Key Components**:
- `AnimatedDrone` - Drone following figure-8 path
- `ParticleTrail` - Motion trail effect
- `Field` - Animated terrain with shader
- `Crops` - Decorative vegetation

### Logistics Demo (`LogisticsDemo.js`)
- Two drones exchanging between abstract hubs
- Package attachment and delivery simulation
- Arc trajectory paths between hubs
- Pulsing hub beacons
- Data particle stream visualization
- Futuristic industrial atmosphere

**Key Components**:
- `Hub` - Abstract warehouse/distribution center
- `LogisticsDrone` - Drone with package pickup/delivery cycle
- `Package` - Animated cargo box with attachment
- `ConnectionLines` - Bezier curve paths between hubs
- `DataParticles` - Floating data stream effect

### Retail Delivery Demo (`RetailDemo.js`)
- Five delivery drones operating simultaneously
- Eight urban buildings with landing pads
- Central distribution hub
- Glowing delivery icons appear during drops
- Street grid and city atmosphere
- Multiple coordinated flight routes

**Key Components**:
- `Building` - Simplified urban structures with windows and landing pads
- `DeliveryDrone` - Multi-route delivery drone
- `DeliveryIcon` - Glowing delivery confirmation marker
- `CityGround` - Urban ground plane
- `Streets` - Grid-based street layout
- `CityParticles` - Atmospheric particles

## Technical Implementation

### Technologies Used
- **React Three Fiber** (@react-three/fiber) - React renderer for Three.js
- **Drei** (@react-three/drei) - Useful helpers for R3F
- **Three.js** - 3D graphics library
- **Next.js 14** - React framework with app router

### 3D Models
All demos use the same quadcopter model:
- Model: `/public/Simple-Quadcopter.glb`
- Preloaded using `useGLTF.preload()` for performance
- Cloned for multiple instances to avoid shared state

### Animation Approach
- **useFrame Hook**: Updates drone positions every frame
- **Parametric Paths**: Mathematical functions define smooth flight paths
- **Time-based Animation**: Uses `clock.getElapsedTime()` for consistent timing
- **Interpolation**: Linear and arc interpolation for smooth movement

### Performance Considerations
- Instanced geometries where possible
- Efficient particle systems with manual buffer updates
- Shadow maps optimized (2048x2048)
- Fog for depth perception and performance
- Frustum culling handled by Three.js

## File Structure

```
src/
├── app/
│   └── demos/
│       ├── page.js          # Main demos page with tabs
│       └── README.md        # This file
└── components/
    └── demos/
        ├── AgriculturalDemo.js  # Agricultural scene
        ├── LogisticsDemo.js     # Logistics scene
        └── RetailDemo.js        # Retail delivery scene
```

## Usage

The Demos page is accessible via the navigation bar at `/demos`.

Users can:
1. Switch between demos using the tab buttons
2. Rotate the view by dragging with the mouse
3. Zoom in/out using the scroll wheel
4. View scene information in the bottom-left overlay
5. Monitor render status in the top-right overlay

## Future Enhancements

Potential improvements:
- Add sound effects for drone movements
- Implement weather effects (rain, fog, wind)
- Add day/night cycle transitions
- Include performance metrics (FPS counter)
- Add VR support for immersive viewing
- Export animations as video
- Add more demo scenarios (rescue, inspection, etc.)

## Notes

- All animations are purely decorative and visual-only
- No backend connectivity required
- Scenes loop indefinitely for continuous demonstration
- Camera controls are consistent across all demos
- Responsive to window resizing