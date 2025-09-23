/**
 * Drone Swarm 3D Visualizer using Three.js
 * 
 * Provides interactive web-based visualization with:
 * - Real-time drone tracking and path visualization
 * - Payload delivery monitoring
 * - Interactive camera controls
 * - WebSocket-based updates
 */

class DroneVisualizer {
    constructor(containerId) {
        this.containerId = containerId;
        this.container = document.getElementById(containerId);
        
        // Three.js components
        this.scene = null;
        this.camera = null;
        this.renderer = null;
        this.controls = null;
        
        // Visualization objects
        this.drones = new Map();
        this.dronePaths = new Map();
        this.payloads = new Map();
        this.pickupMarkers = new Map();
        this.deliveryMarkers = new Map();
        this.obstacles = [];
        this.targets = [];
        
        // Animation system for smooth movement
        this.droneAnimations = new Map(); // Store ongoing animations
        this.animationSpeed = 0.15; // Base animation speed
        
        // Environment
        this.ground = null;
        this.boundaries = null;
        this.environmentBounds = [60, 60, 40]; // default bounds
        
        // WebSocket connection
        this.socket = null;
        this.isConnected = false;
        
        // Settings
        this.showPaths = true;
        this.showGrid = true;
        this.showStats = true;
        
        // Performance tracking
        this.lastUpdate = Date.now();
        this.updateCount = 0;
        this.fps = 0;
        
        // Animation
        this.animationId = null;
        
        this.setupEventListeners();
    }
    
    initialize() {
        console.log('Initializing Drone Visualizer...');
        
        this.setupThreeJS();
        this.setupEnvironment();
        this.setupLighting();
        this.setupWebSocket();
        this.startRenderLoop();
        
        // Hide loading overlay
        setTimeout(() => {
            const loadingOverlay = document.getElementById('loading-overlay');
            if (loadingOverlay) {
                loadingOverlay.style.display = 'none';
            }
        }, 1000);
        
        console.log('Drone Visualizer initialized successfully!');
    }
    
    setupThreeJS() {
        // Create scene
        this.scene = new THREE.Scene();
        this.scene.background = new THREE.Color(0x1f1f1f); // Dark gray background
        
        // Create camera
        const aspect = this.container.clientWidth / this.container.clientHeight;
        this.camera = new THREE.PerspectiveCamera(75, aspect, 0.1, 1000);
        
        // Create renderer
        this.renderer = new THREE.WebGLRenderer({ 
            antialias: true,
            alpha: true 
        });
        this.renderer.setSize(this.container.clientWidth, this.container.clientHeight);
        this.renderer.shadowMap.enabled = true;
        this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
        this.container.appendChild(this.renderer.domElement);
        
        // Setup controls
        this.controls = new THREE.OrbitControls(this.camera, this.renderer.domElement);
        this.controls.enableDamping = true;
        this.controls.dampingFactor = 0.05;
        this.controls.enableZoom = true;
        this.controls.autoRotate = false;
        
        // Position camera for good initial view
        this.setCameraView('overview');
        
        // Handle window resize
        window.addEventListener('resize', () => this.onWindowResize());
    }
    
    setupEnvironment() {
        this.createGround();
        this.createBoundaries();
        this.createCoordinateSystem();
    }
    
    createGround() {
        // Create ground plane with grid (1.5x larger)
        const groundSize = Math.max(...this.environmentBounds) * 1.5;
        const geometry = new THREE.PlaneGeometry(groundSize, groundSize, 30, 30);
        
        // Create grid material
        const material = new THREE.MeshLambertMaterial({ 
            color: 0xff6600, // Orange grid
            wireframe: this.showGrid,
            transparent: true,
            opacity: 0.6
        });
        
        this.ground = new THREE.Mesh(geometry, material);
        this.ground.rotation.x = -Math.PI / 2;
        this.ground.position.set(groundSize/2, 0, groundSize/2);
        this.ground.receiveShadow = true;
        this.scene.add(this.ground);
        
        // Add thicker grid lines (1.5x thicker)
        if (this.showGrid) {
            const gridHelper = new THREE.GridHelper(groundSize, 20, 0xff6600, 0xff6600);
            gridHelper.position.set(groundSize/2, 0.01, groundSize/2);
            gridHelper.material.linewidth = 2; // 1.5x thicker lines
            gridHelper.material.transparent = true;
            gridHelper.material.opacity = 0.8;
            this.scene.add(gridHelper);
        }
    }
    
    createBoundaries() {
        // Create wireframe box for boundaries
        const [width, height, depth] = this.environmentBounds;
        const geometry = new THREE.BoxGeometry(width, depth, height);
        const edges = new THREE.EdgesGeometry(geometry);
        const material = new THREE.LineBasicMaterial({ 
            color: 0x888888, 
            transparent: true, 
            opacity: 0.3 
        });
        
        this.boundaries = new THREE.LineSegments(edges, material);
        this.boundaries.position.set(width/2, depth/2, height/2);
        this.scene.add(this.boundaries);
    }
    
    createCoordinateSystem() {
        // Add coordinate axes for reference
        const axesHelper = new THREE.AxesHelper(10);
        this.scene.add(axesHelper);
    }
    
    setupLighting() {
        // Ambient light
        const ambientLight = new THREE.AmbientLight(0x404040, 0.4);
        this.scene.add(ambientLight);
        
        // Directional light (sun)
        const directionalLight = new THREE.DirectionalLight(0xffffff, 0.8);
        directionalLight.position.set(50, 100, 50);
        directionalLight.castShadow = true;
        directionalLight.shadow.mapSize.width = 2048;
        directionalLight.shadow.mapSize.height = 2048;
        directionalLight.shadow.camera.near = 0.5;
        directionalLight.shadow.camera.far = 500;
        this.scene.add(directionalLight);
        
        // Point light for fill
        const pointLight = new THREE.PointLight(0xffffff, 0.3, 100);
        pointLight.position.set(-50, 50, -50);
        this.scene.add(pointLight);
    }
    
    setupWebSocket() {
        this.socket = io();
        
        this.socket.on('connect', () => {
            console.log('Connected to server');
            this.isConnected = true;
            this.updateConnectionStatus(true);
            
            // Clean up any stale state from previous connection
            this.cleanupDuplicateDrones();
            
            this.socket.emit('request_update');
        });
        
        this.socket.on('disconnect', () => {
            console.log('Disconnected from server');
            this.isConnected = false;
            this.updateConnectionStatus(false);
        });
        
        this.socket.on('scene_update', (data) => {
            this.updateScene(data);
        });
        
        this.socket.on('reset_scene', () => {
            this.resetScene();
        });
    }
    
    updateConnectionStatus(connected) {
        const statusDot = document.getElementById('connection-status');
        const statusText = document.getElementById('connection-text');
        
        if (connected) {
            statusDot.className = 'status-dot connected';
            statusText.textContent = 'Connected';
        } else {
            statusDot.className = 'status-dot disconnected';
            statusText.textContent = 'Disconnected';
        }
    }
    
    updateScene(data) {
        if (!data) return;
        
        // Update environment if bounds changed
        if (data.environment && data.environment.bounds) {
            this.updateEnvironment(data.environment);
        }
        
        // Update drones
        if (data.drones) {
            this.updateDrones(data.drones);
        }
        
        // Update paths
        if (data.paths && this.showPaths) {
            this.updatePaths(data.paths);
        }
        
        // Update payloads
        if (data.payloads) {
            this.updatePayloads(data.payloads);
        }
        
        // Update statistics
        this.updateStatistics(data);
        
        // Update drone performance statistics
        this.updateDroneStatistics(data);
        
        // Track performance
        this.trackPerformance();
    }
    
    updateEnvironment(environmentData) {
        const bounds = environmentData.bounds;
        if (bounds && bounds.length === 3) {
            this.environmentBounds = bounds;
        }
        
        // Update obstacles
        this.clearObstacles();
        if (environmentData.obstacles) {
            environmentData.obstacles.forEach(obstacle => {
                this.createObstacle(obstacle);
            });
        }
        
        // Update targets
        this.clearTargets();
        if (environmentData.targets) {
            environmentData.targets.forEach(target => {
                this.createTarget(target);
            });
        }
    }
    
    updateDrones(dronesData) {
        // Clean up any duplicate drones first
        this.cleanupDuplicateDrones();
        
        // Track current drone IDs from server data
        const activeDroneIds = new Set(dronesData.map(d => String(d.id)));
        
        // Remove drones that are no longer in the server data
        for (const [droneId, droneObject] of this.drones.entries()) {
            if (!activeDroneIds.has(droneId)) {
                console.log(`Removing inactive drone: ${droneId}`);
                this.scene.remove(droneObject);
                this.drones.delete(droneId);
            }
        }
        
        // Update/create drones from server data
        dronesData.forEach(droneData => {
            this.updateDrone(droneData);
        });
    }
    
    cleanupDuplicateDrones() {
        // Get all drone objects currently in scene
        const sceneChildren = [...this.scene.children];
        const droneObjectsInScene = sceneChildren.filter(child => 
            child.userData && child.userData.type === 'drone'
        );
        
        // Track which drone IDs we've seen and their scene objects
        const seenDroneIds = new Map();
        const objectsToRemove = [];
        
        // First pass: identify duplicates and orphans
        droneObjectsInScene.forEach(droneObject => {
            const droneId = droneObject.userData.id;
            
            if (!droneId) {
                // Object without ID - orphan
                console.log('Removing drone object without ID');
                objectsToRemove.push(droneObject);
                return;
            }
            
            if (!this.drones.has(droneId)) {
                // Object not in our tracking map - orphan
                console.log(`Removing orphan drone from scene: ${droneId}`);
                objectsToRemove.push(droneObject);
                return;
            }
            
            if (seenDroneIds.has(droneId)) {
                // Duplicate - remove this one, keep the first
                console.log(`Removing duplicate drone from scene: ${droneId}`);
                objectsToRemove.push(droneObject);
                return;
            }
            
            // This is the first (valid) instance of this drone ID
            seenDroneIds.set(droneId, droneObject);
        });
        
        // Second pass: ensure our tracking map is consistent with scene
        for (const [droneId, trackedObject] of this.drones.entries()) {
            const sceneObject = seenDroneIds.get(droneId);
            
            if (!sceneObject) {
                // Drone in map but not in scene - this is ok, will be added later
                continue;
            }
            
            if (trackedObject !== sceneObject) {
                // Mismatch between tracked object and scene object
                console.log(`Fixing drone object mismatch for ID: ${droneId}`);
                objectsToRemove.push(sceneObject);
                // Update our tracking to the correct object that's in scene
                this.drones.set(droneId, sceneObject);
            }
        }
        
        // Remove all identified objects
        objectsToRemove.forEach(object => {
            this.scene.remove(object);
        });
        
        if (objectsToRemove.length > 0) {
            console.log(`Cleaned up ${objectsToRemove.length} drone objects`);
        }
    }
    
    updateDrone(droneData) {
        // Ensure consistent string ID
        const droneId = String(droneData.id);
        let droneObject = this.drones.get(droneId);
        
        if (!droneObject) {
            // Create new drone only if it doesn't exist
            console.log(`Creating new drone: ${droneId}`);
            droneObject = this.createDroneObject(droneData);
            droneObject.userData.id = droneId;
            droneObject.userData.type = 'drone';
            droneObject.userData.missingFrames = 0;
            
            // Add to our tracking map first
            this.drones.set(droneId, droneObject);
            
            // Then add to scene (more atomic operation)
            this.scene.add(droneObject);
            
        } else {
            // Drone exists, ensure it's in the scene and visible
            if (!this.scene.children.includes(droneObject)) {
                console.log(`Re-adding drone to scene: ${droneId}`);
                this.scene.add(droneObject);
            }
            droneObject.visible = true;
        }
        
        // Create target position
        const targetPosition = new THREE.Vector3(
            droneData.position[0],
            droneData.position[2], // Z -> Y (height)
            droneData.position[1]  // Y -> Z (depth)
        );
        
        // Use smooth animation system instead of direct lerp
        this.animateDroneToPosition(droneObject, targetPosition);
        
        // Ensure drone stays visible
        droneObject.visible = true;
        
        // Update rotation based on velocity
        if (droneData.velocity && droneData.velocity.length === 3) {
            const velocity = new THREE.Vector3(
                droneData.velocity[0],
                droneData.velocity[2],
                droneData.velocity[1]
            );
            
            if (velocity.length() > 0.1) {
                const direction = velocity.normalize();
                droneObject.lookAt(
                    droneObject.position.x + direction.x,
                    droneObject.position.y + direction.y,
                    droneObject.position.z + direction.z
                );
            }
        }
        
        // Update color based on status
        this.updateDroneColor(droneObject, droneData.status);
        
        // Add label with battery info
        this.updateDroneLabel(droneObject, droneData);
        
        // Debug: Log drone info occasionally
        if (Math.random() < 0.01) { // 1% chance per update
            console.log(`Drone ${droneId}: pos=[${droneData.position.map(p => p.toFixed(1)).join(',')}], status=${droneData.status}, visible=${droneObject.visible}`);
        }
    }
    
    animateDroneToPosition(droneObject, targetPosition) {
        const droneId = droneObject.userData.id;
        
        // Cancel any existing animation for this drone
        if (this.droneAnimations.has(droneId)) {
            cancelAnimationFrame(this.droneAnimations.get(droneId).frameId);
        }
        
        const startPosition = droneObject.position.clone();
        const distance = startPosition.distanceTo(targetPosition);
        
        // Skip animation if already very close
        if (distance < 0.01) {
            droneObject.position.copy(targetPosition);
            return;
        }
        
        // Calculate animation duration based on distance (faster for farther moves)
        const animationDuration = Math.min(500, Math.max(100, distance * 200)); // 100-500ms
        const startTime = performance.now();
        
        const animate = (currentTime) => {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / animationDuration, 1.0);
            
            // Use easeOut curve for natural movement
            const easeProgress = 1 - Math.pow(1 - progress, 3);
            
            droneObject.position.lerpVectors(startPosition, targetPosition, easeProgress);
            
            if (progress < 1.0) {
                const frameId = requestAnimationFrame(animate);
                this.droneAnimations.set(droneId, { frameId, startTime, targetPosition });
            } else {
                droneObject.position.copy(targetPosition);
                this.droneAnimations.delete(droneId);
            }
        };
        
        const frameId = requestAnimationFrame(animate);
        this.droneAnimations.set(droneId, { frameId, startTime, targetPosition });
    }
    
    createDroneObject(droneData) {
        // Create drone group to hold the model
        const droneGroup = new THREE.Group();
        
        // Try to load GLTF model, fallback to geometric if it fails
        this.loadDroneGLTF(droneGroup, droneData);
        
        return droneGroup;
    }
    
    loadDroneGLTF(droneGroup, droneData) {
        // Use GLTFLoader to load the Simple-Quadcopter model
        const loader = new THREE.GLTFLoader();
        
        loader.load(
            '/static/models/Simple-Quadcopter.glb',
            (gltf) => {
                // Success callback
                const model = gltf.scene;
                
                // Scale the model down
                model.scale.setScalar(0.05);
                
                // Rotate 90 degrees around Y axis
                model.rotation.y = Math.PI / 2;
                
                // Enable shadows
                model.traverse((child) => {
                    if (child.isMesh) {
                        child.castShadow = true;
                        child.receiveShadow = true;
                    }
                });
                
                // Store reference to model for color updates
                droneGroup.userData.model = model;
                droneGroup.userData.id = droneData.id;
                
                // Add model to the group
                droneGroup.add(model);
                
                console.log(`Loaded GLTF model for drone: ${droneData.id}`);
            },
            (progress) => {
                // Progress callback (optional)
                // console.log('Loading progress:', progress);
            },
            (error) => {
                // Error callback - fallback to geometric drone
                console.warn(`Failed to load GLTF model for drone ${droneData.id}, using geometric fallback:`, error);
                this.createGeometricDrone(droneGroup, droneData);
            }
        );
    }
    
    createGeometricDrone(droneGroup, droneData) {
        // Fallback geometric drone
        // Main body (cylinder)
        const bodyGeometry = new THREE.CylinderGeometry(0.3, 0.3, 0.2, 12);
        const bodyMaterial = new THREE.MeshLambertMaterial({ color: 0x00ccff });
        const body = new THREE.Mesh(bodyGeometry, bodyMaterial);
        body.castShadow = true;
        droneGroup.add(body);
        
        // Propellers
        const propellerPositions = [
            [0.4, 0.1, 0.4], [-0.4, 0.1, 0.4],
            [0.4, 0.1, -0.4], [-0.4, 0.1, -0.4]
        ];
        
        propellerPositions.forEach(pos => {
            const propGeometry = new THREE.CylinderGeometry(0.15, 0.15, 0.05, 8);
            const propMaterial = new THREE.MeshLambertMaterial({ 
                color: 0xcccccc, 
                transparent: true, 
                opacity: 0.8 
            });
            const propeller = new THREE.Mesh(propGeometry, propMaterial);
            propeller.position.set(...pos);
            propeller.castShadow = true;
            droneGroup.add(propeller);
        });
        
        // Store reference to body for color updates
        droneGroup.userData.body = body;
        droneGroup.userData.id = droneData.id;
    }
    
    updateDroneColor(droneObject, status) {
        let color;
        switch (status) {
            case 'carrying':
                color = 0xff8000; // Orange
                break;
            case 'low_battery':
                color = 0xff0000; // Red
                break;
            default:
                color = 0x00ccff; // Cyan
        }
        
        // Update color for 3D model
        if (droneObject.userData.model) {
            droneObject.userData.model.traverse((child) => {
                if (child.isMesh && child.material) {
                    child.material.color.setHex(color);
                }
            });
        }
        
        // Update color for geometric fallback
        const body = droneObject.userData.body;
        if (body && body.material) {
            body.material.color.setHex(color);
        }
    }
    
    updateDroneLabel(droneObject, droneData) {
        // This would require additional text rendering setup
        // For now, we'll skip labels to keep it simple
    }
    
    updatePaths(pathsData) {
        if (!this.showPaths) return;
        
        // Clear old paths that are no longer present
        const activePathIds = new Set(Object.keys(pathsData));
        for (const [id, pathObject] of this.dronePaths) {
            if (!activePathIds.has(id)) {
                this.scene.remove(pathObject);
                this.dronePaths.delete(id);
            }
        }
        
        // Update or create paths
        Object.entries(pathsData).forEach(([droneId, pathPoints]) => {
            this.updateDronePath(droneId, pathPoints);
        });
    }
    
    updateDronePath(droneId, pathPoints) {
        if (pathPoints.length < 2) return;
        
        // Remove old path
        const oldPath = this.dronePaths.get(droneId);
        if (oldPath) {
            this.scene.remove(oldPath);
        }
        
        // Create smooth spline curve from path points
        const points = pathPoints.map(point => new THREE.Vector3(
            point[0],
            point[2], // Z -> Y
            point[1]  // Y -> Z
        ));
        
        // Create smooth spline curve
        const curve = new THREE.CatmullRomCurve3(points);
        const curvePoints = curve.getPoints(Math.max(50, points.length * 10));
        
        // Get unique color for each drone
        const droneColors = [
            0x00ccff, // Cyan
            0xff6600, // Orange  
            0x00ff00, // Green
            0xff00ff, // Magenta
            0xffff00, // Yellow
            0x0066ff, // Blue
            0xff0066, // Pink
            0x66ff00  // Lime
        ];
        const droneIndex = parseInt(droneId) || 0;
        const pathColor = droneColors[droneIndex % droneColors.length];
        
        const geometry = new THREE.BufferGeometry().setFromPoints(curvePoints);
        const material = new THREE.LineDashedMaterial({
            color: pathColor,
            transparent: true,
            opacity: 0.4, // 40% opacity as requested
            dashSize: 0.3,
            gapSize: 0.2,
            linewidth: 4 // Increased weight from 2 to 4px
        });
        
        const pathLine = new THREE.Line(geometry, material);
        pathLine.computeLineDistances(); // Required for dashed lines
        this.dronePaths.set(droneId, pathLine);
        this.scene.add(pathLine);
    }
    
    updatePayloads(payloadsData) {
        // Clear old payloads
        this.clearPayloads();
        
        payloadsData.forEach(payloadData => {
            this.createPayloadVisualization(payloadData);
        });
    }
    
    createPayloadVisualization(payloadData) {
        // Create pickup marker (orange cube)
        const pickupMarker = this.createMarker(
            payloadData.pickup_position,
            0xffcc00, // Orange
            'cube'
        );
        this.pickupMarkers.set(payloadData.id, pickupMarker);
        this.scene.add(pickupMarker);
        
        // Create delivery marker (cyan cube)
        const deliveryMarker = this.createMarker(
            payloadData.delivery_position,
            0x00ccff, // Cyan
            'cube'
        );
        this.deliveryMarkers.set(payloadData.id, deliveryMarker);
        this.scene.add(deliveryMarker);
        
        // Create payload sphere if not delivered
        if (payloadData.status !== 'delivered') {
            const payloadSphere = this.createMarker(
                payloadData.current_position,
                0xcc6600, // Brown/Gold
                'sphere',
                0.3
            );
            this.payloads.set(payloadData.id, payloadSphere);
            this.scene.add(payloadSphere);
        }
    }
    
    createMarker(position, color, shape = 'sphere', scale = 0.5) {
        let geometry;
        if (shape === 'cube') {
            geometry = new THREE.BoxGeometry(scale, scale, scale);
        } else {
            geometry = new THREE.SphereGeometry(scale, 12, 12);
        }
        
        const material = new THREE.MeshLambertMaterial({ color: color });
        const marker = new THREE.Mesh(geometry, material);
        marker.position.set(
            position[0],
            position[2], // Z -> Y
            position[1]  // Y -> Z
        );
        marker.castShadow = true;
        
        return marker;
    }
    
    createObstacle(obstacleData) {
        const geometry = new THREE.SphereGeometry(obstacleData.radius, 16, 16);
        const material = new THREE.MeshLambertMaterial({ 
            color: 0xff4444, 
            transparent: true, 
            opacity: 0.7 
        });
        
        const obstacle = new THREE.Mesh(geometry, material);
        obstacle.position.set(
            obstacleData.position[0],
            obstacleData.position[2], // Z -> Y
            obstacleData.position[1]  // Y -> Z
        );
        obstacle.castShadow = true;
        
        this.obstacles.push(obstacle);
        this.scene.add(obstacle);
    }
    
    createTarget(targetData) {
        const size = (targetData.radius || 2.0) * 0.8; // Make them smaller cubes
        const geometry = new THREE.BoxGeometry(size, size, size);
        const color = targetData.reached ? 0x44ff44 : 0x4444ff; // Green if reached, blue if not
        const material = new THREE.MeshLambertMaterial({ 
            color: color, 
            transparent: true, 
            opacity: 0.8 
        });
        
        const target = new THREE.Mesh(geometry, material);
        target.position.set(
            targetData.position[0],
            targetData.position[2], // Z -> Y
            targetData.position[1]  // Y -> Z
        );
        
        this.targets.push(target);
        this.scene.add(target);
    }
    
    clearObstacles() {
        this.obstacles.forEach(obstacle => this.scene.remove(obstacle));
        this.obstacles = [];
    }
    
    clearTargets() {
        this.targets.forEach(target => this.scene.remove(target));
        this.targets = [];
    }
    
    clearPayloads() {
        this.payloads.forEach(payload => this.scene.remove(payload));
        this.pickupMarkers.forEach(marker => this.scene.remove(marker));
        this.deliveryMarkers.forEach(marker => this.scene.remove(marker));
        this.payloads.clear();
        this.pickupMarkers.clear();
        this.deliveryMarkers.clear();
    }
    
    updateStatistics(data) {
        if (!this.showStats) return;
        
        const activeDrones = data.drones ? data.drones.length : 0;
        const totalPayloads = data.payloads ? data.payloads.length : 0;
        const deliveredPayloads = data.payloads ? 
            data.payloads.filter(p => p.status === 'delivered').length : 0;
        
        document.getElementById('active-drones').textContent = activeDrones;
        document.getElementById('total-payloads').textContent = totalPayloads;
        document.getElementById('delivered-payloads').textContent = deliveredPayloads;
        document.getElementById('update-rate').textContent = `${this.fps.toFixed(1)} Hz`;
    }
    
    updateDroneStatistics(data) {
        if (!data.drone_statistics) return;
        
        const stats = data.drone_statistics;
        
        // Update overall statistics
        const overallSuccessRate = (stats.overall_success_rate * 100).toFixed(1);
        document.getElementById('overall-success-rate').textContent = `${overallSuccessRate}%`;
        document.getElementById('total-deliveries').textContent = stats.total_deliveries;
        
        // Update individual drone performance
        const droneList = document.getElementById('drone-performance-list');
        droneList.innerHTML = ''; // Clear existing content
        
        // Get list of all active drones to ensure we show all of them
        const activeDrones = data.drones ? data.drones.map(d => String(d.id)) : [];
        const allDroneIds = new Set([
            ...Object.keys(stats.per_drone),
            ...activeDrones
        ]);
        
        // Create drone performance items for all drones
        Array.from(allDroneIds).sort((a, b) => parseInt(a) - parseInt(b)).forEach(droneId => {
            const droneStats = stats.per_drone[droneId] || {
                deliveries: 0,
                attempts: 0,
                success_rate: 0.0,
                avg_delivery_time: 0.0
            };
            
            const droneItem = this.createDronePerformanceItem(droneId, droneStats);
            droneList.appendChild(droneItem);
        });
    }
    
    createDronePerformanceItem(droneId, stats) {
        const item = document.createElement('div');
        item.className = 'drone-item';
        
        const successRate = (stats.success_rate * 100).toFixed(1);
        const avgDeliveryTime = stats.avg_delivery_time > 0 ? 
            (stats.avg_delivery_time / 50).toFixed(1) : '0'; // Convert steps to seconds (assuming 50 steps/sec)
        
        // Determine success rate class
        let successClass = 'low';
        if (stats.success_rate >= 0.8) successClass = 'high';
        else if (stats.success_rate >= 0.5) successClass = 'medium';
        
        item.innerHTML = `
            <div class="drone-header">
                <span class="drone-id">Drone ${droneId}</span>
                <span class="success-rate ${successClass}">${successRate}%</span>
            </div>
            <div class="drone-metrics">
                <div class="metric">
                    <span class="metric-label">Deliveries:</span>
                    <span class="metric-value">${stats.deliveries}</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Attempts:</span>
                    <span class="metric-value">${stats.attempts}</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Avg Time:</span>
                    <span class="metric-value">${avgDeliveryTime}s</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Success:</span>
                    <span class="metric-value">${successRate}%</span>
                </div>
            </div>
        `;
        
        return item;
    }
    
    trackPerformance() {
        this.updateCount++;
        const now = Date.now();
        const elapsed = now - this.lastUpdate;
        
        if (elapsed >= 1000) { // Update every second
            this.fps = this.updateCount / (elapsed / 1000);
            this.updateCount = 0;
            this.lastUpdate = now;
        }
    }
    
    setupEventListeners() {
        // Simulation controls
        document.getElementById('start-btn')?.addEventListener('click', () => {
            this.socket?.emit('control_simulation', { command: 'start' });
        });
        
        document.getElementById('stop-btn')?.addEventListener('click', () => {
            this.socket?.emit('control_simulation', { command: 'stop' });
        });
        
        document.getElementById('reset-btn')?.addEventListener('click', () => {
            this.socket?.emit('control_simulation', { command: 'reset' });
        });
        
        // View options
        document.getElementById('show-paths')?.addEventListener('change', (e) => {
            this.showPaths = e.target.checked;
            if (!this.showPaths) {
                this.dronePaths.forEach(path => this.scene.remove(path));
                this.dronePaths.clear();
            }
        });
        
        document.getElementById('show-grid')?.addEventListener('change', (e) => {
            this.showGrid = e.target.checked;
            if (this.ground) {
                this.ground.material.wireframe = this.showGrid;
            }
        });
        
        document.getElementById('show-stats')?.addEventListener('change', (e) => {
            this.showStats = e.target.checked;
            const statsPanel = document.getElementById('stats-panel');
            if (statsPanel) {
                statsPanel.style.display = this.showStats ? 'block' : 'none';
            }
        });
        
        // Camera presets
        document.getElementById('overview-view')?.addEventListener('click', () => {
            this.setCameraView('overview');
        });
        
        document.getElementById('follow-view')?.addEventListener('click', () => {
            this.setCameraView('follow');
        });
        
        document.getElementById('side-view')?.addEventListener('click', () => {
            this.setCameraView('side');
        });
    }
    
    setCameraView(viewType) {
        const [width, height, depth] = this.environmentBounds;
        const maxDim = Math.max(width, height, depth);
        
        switch (viewType) {
            case 'overview':
                this.camera.position.set(
                    width * 1.2,
                    depth * 1.5,
                    height * 1.2
                );
                this.controls.target.set(width/2, 0, height/2);
                break;
                
            case 'follow':
                // Follow the first active drone if available
                const firstDrone = this.drones.values().next().value;
                if (firstDrone) {
                    const dronePos = firstDrone.position;
                    this.camera.position.set(
                        dronePos.x - 10,
                        dronePos.y + 5,
                        dronePos.z - 10
                    );
                    this.controls.target.copy(dronePos);
                }
                break;
                
            case 'side':
                this.camera.position.set(
                    -maxDim * 0.5,
                    depth * 0.8,
                    height/2
                );
                this.controls.target.set(width/2, 0, height/2);
                break;
        }
        
        this.controls.update();
    }
    
    resetScene() {
        // Clear all dynamic objects
        this.drones.clear();
        this.dronePaths.clear();
        this.clearPayloads();
        this.clearObstacles();
        this.clearTargets();
        
        // Remove all objects from scene except lighting and ground
        const objectsToRemove = [];
        this.scene.traverse((object) => {
            if (object !== this.scene && object !== this.ground && 
                object !== this.boundaries && object.type !== 'Light') {
                objectsToRemove.push(object);
            }
        });
        
        objectsToRemove.forEach(object => {
            this.scene.remove(object);
        });
        
        console.log('Scene reset');
    }
    
    startRenderLoop() {
        const animate = () => {
            this.animationId = requestAnimationFrame(animate);
            
            // Update controls
            this.controls.update();
            
            // Render scene
            this.renderer.render(this.scene, this.camera);
        };
        
        animate();
        console.log('Render loop started');
    }
    
    onWindowResize() {
        const width = this.container.clientWidth;
        const height = this.container.clientHeight;
        
        this.camera.aspect = width / height;
        this.camera.updateProjectionMatrix();
        this.renderer.setSize(width, height);
    }
    
    dispose() {
        // Clean up resources
        if (this.animationId) {
            cancelAnimationFrame(this.animationId);
        }
        
        if (this.socket) {
            this.socket.disconnect();
        }
        
        if (this.renderer) {
            this.renderer.dispose();
        }
        
        console.log('Visualizer disposed');
    }
}
