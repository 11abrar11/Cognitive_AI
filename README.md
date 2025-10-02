Traffic Signal Control System
Overview

This is an intelligent traffic signal control system built with SUMO (Simulation of Urban MObility) that implements both rule-based and reinforcement learning approaches for adaptive traffic management. The application simulates urban traffic scenarios with realistic 3D vehicle models (cars, buses, trucks, ambulances, police cars, firetrucks) and uses either heuristic rules or learned policies to dynamically optimize traffic flow and prioritize emergency vehicles.
User Preferences

Preferred communication style: Simple, everyday language.
Recent Changes (October 2, 2025)
Critical Fixes Applied

    Fixed module import hang: Removed slow glob operations on /nix/store/ that were causing run.py to hang on import. OpenGL library path setup was commented out as it was causing 15-20 second delays.

    Fixed SUMO vehicle shape errors:
        Changed guiShape='bus/city' to guiShape='bus' (deprecated shape name)
        Changed guiShape='truck/box' to guiShape='delivery' (unknown shape name)
        All 8 vehicle types now use correct SUMO shape names

Current Status

    ✅ SUMO simulation runs successfully with TraCI
    ✅ Emergency vehicle detection and priority working correctly
    ✅ Dashboard accessible on port 5000
    ✅ All vehicle types (car, bus, bike, ambulance, police, firetruck, truck, motorcycle) functioning properly

System Architecture
Core Architecture Pattern

The system follows a simulation-controller-dashboard architecture with three main components:

    SUMO Traffic Simulation Engine: Handles the underlying traffic physics and visualization using TraCI (Traffic Control Interface)
    Traffic Controllers: Abstract controller interface with two implementations (rule-based and DQN-based reinforcement learning)
    Streamlit Dashboard: Real-time monitoring and control interface for metrics visualization and simulation control

State Management: File-based JSON exchange for metrics and training statistics between simulation and dashboard processes. This approach was chosen for simplicity and to avoid database overhead for this simulation-focused application.
Traffic Control Strategy Pattern

The application implements the Strategy Pattern for traffic control:

    Base Controller (TrafficController): Abstract base class defining the interface with common functionality for metrics tracking and emergency vehicle detection
    Rule-Based Controller: Uses heuristic rules prioritizing emergency vehicles, preventing lane starvation, and optimizing queue lengths based on waiting times and occupancy
    DQN Agent Controller: Deep Q-Network reinforcement learning agent with experience replay buffer, target networks, and epsilon-greedy exploration

Design Rationale: The abstract controller approach allows seamless switching between control strategies without modifying simulation logic. This supports experimentation and comparison of different traffic control algorithms on the same network.
Emergency Vehicle Priority System

Emergency vehicles (ambulances, police cars, firetrucks) receive forced immediate phase switching:

    Real-time detection within controlled lanes of traffic lights using vehicle type classification
    Active phase forcing using traci.trafficlight.setPhase() to immediately override normal signal cycles
    Minimum 15-second green hold using traci.trafficlight.setPhaseDuration() to ensure safe passage through intersections
    Priority ranking by vehicle type, waiting time, and proximity to intersection
    Duplicate handling prevention through tracked vehicle sets

Design Rationale: Emergency response time is critical, so the controller actively forces SUMO to switch phases immediately when emergency vehicles are detected, rather than just recommending a desired phase. This architecture bypasses the normal traffic signal cycle for urgent situations.

Pros: Minimizes emergency vehicle wait times, realistic emergency response behavior Cons: May temporarily disrupt regular traffic flow, requires careful tuning to avoid excessive disruption
Procedural Network Generation

The simulation uses a procedurally generated 3x3 grid network:

    250m spacing between intersections for realistic urban density
    2-lane bidirectional roads with proper lane markings
    9 traffic light-controlled intersections at grid intersections
    Dynamic route generation with configurable vehicle type distributions
    Urban elements including 3D buildings with varying heights, points of interest (trees, streetlights), and pedestrian infrastructure

Design Rationale: Procedural generation allows easy scaling and modification of the network without manual SUMO netconvert work. The 3x3 grid provides sufficient complexity for testing while remaining manageable for visualization and analysis.

Alternative Considered: Real-world OpenStreetMap import was considered but rejected due to complexity of integration and desire for controlled experimental conditions.
Reinforcement Learning Architecture

The DQN agent uses:

    Q-Network and Target Network: Separate networks for stability during training
    Experience Replay Buffer: Deque with 10,000 transitions for breaking temporal correlations
    Epsilon-Greedy Exploration: Decaying exploration from 1.0 to 0.01 minimum
    State Representation: 30-dimensional feature vector including queue lengths, waiting times, occupancy, phase information, and emergency vehicle presence
    Action Space: 4 discrete actions corresponding to traffic light phases

Design Rationale: DQN was chosen for its proven effectiveness in discrete action spaces and ability to handle high-dimensional state spaces. The target network stabilizes training by providing consistent Q-value targets.

Pros: Can learn complex policies beyond hand-coded rules, adapts to traffic patterns Cons: Requires significant training time, less interpretable than rule-based approach
Multi-Process Launcher Architecture

The application uses a dual-process launcher (start_application.py):

    Streamlit dashboard process on port 5000
    SUMO simulation process with TraCI control
    Coordinated shutdown handling using signal handlers
    Thread-based process monitoring

Design Rationale: Separating dashboard and simulation into distinct processes allows independent restarts and better resource isolation. The launcher provides a unified entry point for the application.
SUMO Environment Setup

Enhanced SUMO detection logic handles multiple installation methods:

    Eclipse SUMO Python package detection via site-packages
    System SUMO installation detection via binary path
    OpenGL library path configuration for Nix environments

Design Rationale: The application needs to work across different deployment environments (local, Replit, Nix). The flexible detection logic ensures SUMO_HOME is correctly configured regardless of installation method.
External Dependencies
Core Simulation Framework

    SUMO (Simulation of Urban MObility): Traffic simulation engine providing the physics, visualization, and TraCI control interface
    TraCI (Traffic Control Interface): Python API for real-time control and querying of SUMO simulations

Machine Learning & Scientific Computing

    PyTorch: Deep learning framework for DQN neural networks (CPU/CUDA support)
    NumPy: Numerical computing for state representation and reward calculations

Dashboard & Visualization

    Streamlit: Web-based dashboard framework for real-time metrics visualization
    Matplotlib: Plotting library for training curves and traffic metrics
    Pandas: Data manipulation for metrics aggregation and display

System Integration

    Python subprocess: For launching SUMO and dashboard processes
    Python threading: For concurrent process monitoring
    JSON: File-based state exchange between processes

Optional Enhancements

    sumolib: SUMO's Python utilities for network analysis and route optimization (gracefully degrades if unavailable)

Environment Considerations

The application is designed to work in containerized and Nix-based environments with special handling for:

    OpenGL library path configuration for SUMO GUI rendering
    Flexible SUMO_HOME detection across installation methods
    Headless Streamlit server configuration for cloud deployment
How To Run:
    Install all the required dependencies and put this command: 
    
    python3 start_application.py --auto-start --mode rule
   Follow the commands below on your terminal to setup the environment and download all the dependencies:
                   
                   sudo apt install python3.10-venv
                   python3 -m venv venv
                   source venv/bin/activate

            
        
