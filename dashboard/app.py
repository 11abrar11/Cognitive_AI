import streamlit as st
import json
import time
import os
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime, timedelta
import subprocess
import threading

# Page configuration
st.set_page_config(
    page_title="Traffic Signal Control Dashboard",
    page_icon="🚦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'simulation_process' not in st.session_state:
    st.session_state.simulation_process = None
if 'last_update' not in st.session_state:
    st.session_state.last_update = datetime.now()

def load_metrics():
    """Load current simulation metrics"""
    try:
        if os.path.exists('dashboard/metrics.json'):
            with open('dashboard/metrics.json', 'r') as f:
                return json.load(f)
    except:
        pass
    return {
        'avg_waiting_time': 0.0,
        'throughput': 0.0,
        'total_vehicles': 0,
        'emergency_vehicles': 0,
        'regular_vehicles': 0,
        'queue_lengths': {},
        'emergency_vehicle_list': []
    }

def load_training_stats():
    """Load RL training statistics"""
    try:
        if os.path.exists('dashboard/training_stats.json'):
            with open('dashboard/training_stats.json', 'r') as f:
                return json.load(f)
    except:
        pass
    return {'rewards': [], 'epsilon': [], 'losses': []}

def save_control_mode(mode):
    """Save control mode to file"""
    os.makedirs('dashboard', exist_ok=True)
    with open('dashboard/control_mode.txt', 'w') as f:
        f.write(mode)

def save_vehicle_rate(rate):
    """Save vehicle spawn rate to file"""
    os.makedirs('dashboard', exist_ok=True)
    with open('dashboard/vehicle_rate.txt', 'w') as f:
        f.write(str(rate))

def load_control_mode():
    """Load current control mode"""
    try:
        if os.path.exists('dashboard/control_mode.txt'):
            with open('dashboard/control_mode.txt', 'r') as f:
                return f.read().strip()
    except:
        pass
    return 'Rule-based'

def load_vehicle_rate():
    """Load current vehicle spawn rate"""
    try:
        if os.path.exists('dashboard/vehicle_rate.txt'):
            with open('dashboard/vehicle_rate.txt', 'r') as f:
                return int(f.read().strip())
    except:
        pass
    return 50

def start_simulation(mode, gui=True):
    """Start the traffic simulation"""
    if st.session_state.simulation_process is not None:
        try:
            st.session_state.simulation_process.terminate()
            st.session_state.simulation_process.wait(timeout=5)
        except:
            pass
    
    cmd = ['python', 'run.py', '--mode', mode]
    if gui:
        cmd.append('--gui')
    
    try:
        st.session_state.simulation_process = subprocess.Popen(
            cmd, 
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE,
            text=True
        )
        return True
    except Exception as e:
        st.error(f"Failed to start simulation: {e}")
        return False

def stop_simulation():
    """Stop the running simulation"""
    if st.session_state.simulation_process is not None:
        try:
            st.session_state.simulation_process.terminate()
            st.session_state.simulation_process.wait(timeout=5)
            st.session_state.simulation_process = None
            return True
        except:
            try:
                st.session_state.simulation_process.kill()
                st.session_state.simulation_process = None
                return True
            except:
                pass
    return False

def is_simulation_running():
    """Check if simulation is currently running"""
    if st.session_state.simulation_process is None:
        return False
    return st.session_state.simulation_process.poll() is None

# Main dashboard layout
st.title("🚦 Traffic Signal Control Dashboard")
st.markdown("Real-time monitoring and control of traffic simulation")

# Sidebar controls
with st.sidebar:
    st.header("🎛️ Control Panel")
    
    # Simulation control
    st.subheader("Simulation Control")
    
    current_mode = load_control_mode()
    control_mode = st.radio(
        "Control Mode:",
        options=["Rule-based", "RL-based"],
        index=0 if current_mode == "Rule-based" else 1,
        help="Choose between rule-based traffic control or reinforcement learning"
    )
    
    if control_mode != current_mode:
        save_control_mode(control_mode)
        st.success(f"Control mode changed to {control_mode}")
        time.sleep(0.5)
        st.rerun()
    
    current_rate = load_vehicle_rate()
    vehicle_rate = st.slider(
        "Vehicle Spawn Rate (vehicles/minute):",
        min_value=0,
        max_value=100,
        value=current_rate,
        step=5,
        help="Control how frequently new vehicles are spawned"
    )
    
    if vehicle_rate != current_rate:
        save_vehicle_rate(vehicle_rate)
        st.success(f"Vehicle rate changed to {vehicle_rate}/min")
    
    st.divider()
    
    # Simulation status and controls
    running = is_simulation_running()
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("▶️ Start", disabled=running, use_container_width=True):
            mode = 'rl' if control_mode == 'RL-based' else 'rule'
            if start_simulation(mode, gui=True):
                st.success("Simulation started!")
                time.sleep(1)
                st.rerun()
    
    with col2:
        if st.button("⏹️ Stop", disabled=not running, use_container_width=True):
            if stop_simulation():
                st.success("Simulation stopped!")
                time.sleep(1)
                st.rerun()
    
    # Status indicator
    if running:
        st.success("🟢 Simulation Running")
    else:
        st.error("🔴 Simulation Stopped")
    
    st.divider()
    
    # Quick stats
    st.subheader("📊 Quick Stats")
    metrics = load_metrics()
    
    st.metric("Total Vehicles", metrics['total_vehicles'])
    st.metric("Emergency Vehicles", metrics.get('emergency_vehicles', 0))
    st.metric("Avg Wait Time", f"{metrics['avg_waiting_time']:.1f}s")
    st.metric("Throughput", f"{metrics['throughput']:.1f}/min")

# Main content area
tab1, tab2, tab3, tab4 = st.tabs(["📈 Real-time Metrics", "🚨 Emergency Vehicles", "🧠 AI Training", "🗺️ Network Status"])

with tab1:
    st.header("Real-time Traffic Metrics")
    
    # Auto-refresh mechanism
    if running:
        placeholder = st.empty()
        
        # Create metrics display
        metrics = load_metrics()
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "Average Waiting Time",
                f"{metrics['avg_waiting_time']:.1f}s",
                delta=None
            )
        
        with col2:
            st.metric(
                "Throughput",
                f"{metrics['throughput']:.1f} vehicles/min",
                delta=None
            )
        
        with col3:
            st.metric(
                "Total Vehicles",
                metrics['total_vehicles'],
                delta=None
            )
        
        with col4:
            emergency_count = metrics.get('emergency_vehicles', 0)
            st.metric(
                "Emergency Vehicles",
                emergency_count,
                delta=None
            )
        
        # Queue lengths visualization
        if metrics['queue_lengths']:
            st.subheader("Lane Queue Lengths")
            
            queue_data = metrics['queue_lengths']
            if queue_data:
                df = pd.DataFrame(list(queue_data.items()), columns=['Lane', 'Queue Length'])
                df = df[df['Queue Length'] > 0].sort_values('Queue Length', ascending=False)
                
                if not df.empty:
                    fig, ax = plt.subplots(figsize=(12, 6))
                    bars = ax.bar(df['Lane'], df['Queue Length'], color='#FF6B6B')
                    ax.set_xlabel('Lane ID')
                    ax.set_ylabel('Number of Vehicles')
                    ax.set_title('Current Queue Lengths by Lane')
                    plt.xticks(rotation=45, ha='right')
                    plt.tight_layout()
                    
                    # Add value labels on bars
                    for bar in bars:
                        height = bar.get_height()
                        ax.text(bar.get_x() + bar.get_width()/2., height,
                               f'{int(height)}', ha='center', va='bottom')
                    
                    st.pyplot(fig)
                    plt.close()
                else:
                    st.info("✅ All lanes are clear - no queues detected!")
        
        # Auto-refresh every 2 seconds
        if running:
            time.sleep(2)
            st.rerun()
    else:
        st.info("Start the simulation to see real-time metrics")

with tab2:
    st.header("🚨 Emergency Vehicle Tracking")
    
    metrics = load_metrics()
    emergency_vehicles = metrics.get('emergency_vehicle_list', [])
    
    if emergency_vehicles:
        st.subheader(f"Active Emergency Vehicles ({len(emergency_vehicles)})")
        
        # Create a dataframe for emergency vehicles
        df_emergency = pd.DataFrame(emergency_vehicles)
        
        if not df_emergency.empty:
            # Add status indicators
            df_emergency['Status'] = df_emergency.apply(
                lambda row: "🚨 Priority Active" if row.get('has_priority', False) else "⏳ In Traffic", 
                axis=1
            )
            
            # Display in a nice table
            st.dataframe(
                df_emergency[['vehicle_id', 'vehicle_type', 'current_lane', 'Status']],
                column_config={
                    'vehicle_id': 'Vehicle ID',
                    'vehicle_type': 'Type',
                    'current_lane': 'Current Lane',
                    'Status': 'Status'
                },
                use_container_width=True
            )
            
            # Emergency vehicle type distribution
            type_counts = df_emergency['vehicle_type'].value_counts()
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Emergency Vehicle Types")
                fig, ax = plt.subplots(figsize=(8, 6))
                colors = ['#FF6B6B', '#4ECDC4', '#45B7D1']
                wedges, texts, autotexts = ax.pie(
                    type_counts.values, 
                    labels=type_counts.index, 
                    autopct='%1.1f%%',
                    colors=colors,
                    startangle=90
                )
                ax.set_title('Emergency Vehicle Distribution')
                st.pyplot(fig)
                plt.close()
            
            with col2:
                st.subheader("Priority Interventions")
                priority_count = df_emergency['has_priority'].sum() if 'has_priority' in df_emergency.columns else 0
                total_emergency = len(df_emergency)
                
                st.metric("Active Priority Requests", priority_count)
                st.metric("Total Emergency Vehicles", total_emergency)
                
                if total_emergency > 0:
                    priority_rate = (priority_count / total_emergency) * 100
                    st.metric("Priority Intervention Rate", f"{priority_rate:.1f}%")
    else:
        st.info("No emergency vehicles currently active in the simulation")
        
        # Show historical emergency vehicle stats if available
        st.subheader("Emergency Vehicle Configuration")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.info("🚑 **Ambulance**\n- Max Speed: 35 m/s\n- Priority: Highest\n- Color: Red")
        
        with col2:
            st.info("🚓 **Police**\n- Max Speed: 35 m/s\n- Priority: High\n- Color: Red")
        
        with col3:
            st.info("🚒 **Fire Truck**\n- Max Speed: 30 m/s\n- Priority: Highest\n- Color: Red")

with tab3:
    st.header("🧠 AI Training Dashboard")
    
    if control_mode == "RL-based":
        training_stats = load_training_stats()
        
        if training_stats['rewards'] or training_stats['epsilon']:
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Training Rewards")
                if training_stats['rewards']:
                    fig, ax = plt.subplots(figsize=(10, 6))
                    ax.plot(training_stats['rewards'], color='#45B7D1', linewidth=2)
                    ax.set_xlabel('Episode')
                    ax.set_ylabel('Reward')
                    ax.set_title('Training Rewards Over Time')
                    ax.grid(True, alpha=0.3)
                    st.pyplot(fig)
                    plt.close()
                else:
                    st.info("Training rewards will appear here during RL training")
            
            with col2:
                st.subheader("Exploration Rate (Epsilon)")
                if training_stats['epsilon']:
                    fig, ax = plt.subplots(figsize=(10, 6))
                    ax.plot(training_stats['epsilon'], color='#FF6B6B', linewidth=2)
                    ax.set_xlabel('Episode')
                    ax.set_ylabel('Epsilon')
                    ax.set_title('Exploration Rate Decay')
                    ax.grid(True, alpha=0.3)
                    st.pyplot(fig)
                    plt.close()
                else:
                    st.info("Epsilon decay curve will appear here during RL training")
            
            # Training losses
            if training_stats.get('losses'):
                st.subheader("Training Losses")
                fig, ax = plt.subplots(figsize=(12, 6))
                ax.plot(training_stats['losses'], color='#4ECDC4', linewidth=2)
                ax.set_xlabel('Training Step')
                ax.set_ylabel('Loss')
                ax.set_title('Neural Network Training Loss')
                ax.grid(True, alpha=0.3)
                st.pyplot(fig)
                plt.close()
        else:
            st.info("Start the simulation in RL mode to see training statistics")
    else:
        st.info("Switch to RL-based control mode to see AI training metrics")

with tab4:
    st.header("🗺️ Network Status")
    
    metrics = load_metrics()
    
    # Traffic light status
    st.subheader("Traffic Light Network")
    
    # Simulate traffic light grid for visualization
    if metrics['queue_lengths']:
        st.write("**Current Network State:**")
        
        # Create a simple grid representation
        intersections = ['TL_1_1', 'TL_1_2', 'TL_2_1', 'TL_2_2']  # 2x2 grid example
        
        col1, col2 = st.columns(2)
        
        with col1:
            for i, tl_id in enumerate(intersections[:2]):
                queue_sum = sum([q for lane, q in metrics['queue_lengths'].items() if tl_id.lower() in lane.lower()])
                status = "🔴 Congested" if queue_sum > 5 else "🟡 Moderate" if queue_sum > 2 else "🟢 Clear"
                st.write(f"**{tl_id}**: {status} ({queue_sum} vehicles)")
        
        with col2:
            for i, tl_id in enumerate(intersections[2:]):
                queue_sum = sum([q for lane, q in metrics['queue_lengths'].items() if tl_id.lower() in lane.lower()])
                status = "🔴 Congested" if queue_sum > 5 else "🟡 Moderate" if queue_sum > 2 else "🟢 Clear"
                st.write(f"**{tl_id}**: {status} ({queue_sum} vehicles)")
    
    # Network statistics
    st.subheader("Network Performance")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Network Efficiency", "85%", delta="2%")
    
    with col2:
        total_lanes = len(metrics['queue_lengths']) if metrics['queue_lengths'] else 24
        congested_lanes = len([q for q in metrics['queue_lengths'].values() if q > 3]) if metrics['queue_lengths'] else 0
        st.metric("Congested Lanes", f"{congested_lanes}/{total_lanes}")
    
    with col3:
        avg_queue = np.mean(list(metrics['queue_lengths'].values())) if metrics['queue_lengths'] else 0
        st.metric("Avg Queue Length", f"{avg_queue:.1f}")

# Auto-refresh for real-time updates
if running:
    st.session_state.last_update = datetime.now()
    # Refresh every 3 seconds when simulation is running
    time.sleep(3)
    st.rerun()

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: #666; padding: 20px;'>
    🚦 Traffic Signal Control System | Built with Streamlit & SUMO | Real-time AI Traffic Management
    </div>
    """, 
    unsafe_allow_html=True
)
