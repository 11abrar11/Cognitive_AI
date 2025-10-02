import os
import sys
import argparse
import subprocess
import json
import time
from pathlib import Path
import glob

# Fix OpenGL library path for SUMO in Nix environment (skip slow glob operations)
# This is only needed for SUMO GUI rendering in Nix environments
# The glob operations are extremely slow, so we skip them unless explicitly needed

def setup_sumo_environment():
    """Enhanced SUMO environment setup with better detection"""
    sumo_home = None
    
    try:
        result = subprocess.run(['which', 'sumo'], capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            sumo_path = result.stdout.strip()
            if '.pythonlibs' in sumo_path or 'site-packages' in sumo_path:
                import site
                site_packages = site.getsitepackages()[0]
                sumo_package_path = os.path.join(site_packages, 'sumo')
                if os.path.exists(sumo_package_path):
                    sumo_home = sumo_package_path
                    print(f"✓ SUMO_HOME set from eclipse-sumo package: {sumo_home}")
            else:
                base_path = str(Path(sumo_path).parent.parent)
                for possible_sumo_home in [base_path, os.path.join(base_path, 'share', 'sumo'), '/usr/share/sumo']:
                    tools_path = os.path.join(possible_sumo_home, 'tools')
                    if os.path.exists(tools_path):
                        sumo_home = possible_sumo_home
                        print(f"✓ SUMO_HOME set from system SUMO: {sumo_home}")
                        break
            
            if sumo_home:
                os.environ['SUMO_HOME'] = sumo_home
    except Exception:
        pass
    
    if not sumo_home:
        try:
            import site
            site_packages = site.getsitepackages()[0]
            sumo_package_path = os.path.join(site_packages, 'sumo')
            if os.path.exists(sumo_package_path):
                sumo_home = sumo_package_path
                os.environ['SUMO_HOME'] = sumo_home
                print(f"✓ SUMO_HOME set from eclipse-sumo package: {sumo_home}")
            else:
                print("✗ Error: SUMO not found. Please install SUMO or eclipse-sumo package.")
                sys.exit(1)
        except Exception as e:
            print(f"✗ Error: SUMO not found: {e}")
            sys.exit(1)
    
    if sumo_home:
        tools_path = os.path.join(sumo_home, 'tools')
        if os.path.exists(tools_path) and tools_path not in sys.path:
            sys.path.insert(0, tools_path)
            print(f"✓ Added SUMO tools to path: {tools_path}")
    
    try:
        import traci
        import sumolib
        print("✓ TraCI and sumolib imported successfully")
        return True
    except ImportError as e:
        print(f"✗ Error importing SUMO modules: {e}")
        print(f"  SUMO_HOME: {sumo_home}")
        print(f"  sys.path: {sys.path[:3]}")
        sys.exit(1)

setup_sumo_environment()

import traci
from network.generate_network import generate_3x3_grid
from network.vehicle_types import create_vehicle_types
from network.route_generator import RouteGenerator
from network.urban_elements import create_urban_elements, create_3d_gui_settings
from config.rule_based_controller import RuleBasedController
from config.dqn_agent import DQNAgent
import xml.etree.ElementTree as ET

class TrafficSimulation:
    def __init__(self, mode='rule', gui=True):
        self.mode = mode
        self.gui = gui
        self.network_dir = 'network'
        self.config_file = os.path.join(self.network_dir, 'simulation.sumocfg')
        self.controller = None
        self.vehicle_counter = 0
        self.last_spawn_time = 0
        self.spawn_interval = 2.0  # Default spawn interval
        
        # Create necessary directories
        os.makedirs('dashboard', exist_ok=True)
        os.makedirs('models', exist_ok=True)
        os.makedirs('logs', exist_ok=True)
        
        # Initialize dashboard files
        with open('dashboard/control_mode.txt', 'w') as f:
            f.write('RL-based' if mode == 'rl' else 'Rule-based')
        
        with open('dashboard/vehicle_rate.txt', 'w') as f:
            f.write('50')
    
    def generate_config_files(self):
        """Generate all SUMO configuration files with enhanced features"""
        print("\n🔧 Generating enhanced SUMO network...")
        net_file = generate_3x3_grid()
        
        print("🚗 Creating enhanced vehicle types...")
        vtypes_file = create_vehicle_types()
        
        print("🌳 Creating urban elements...")
        create_urban_elements(self.network_dir)
        
        print("🎨 Creating 3D GUI settings...")
        create_3d_gui_settings(self.network_dir)
        
        print("🛣️  Generating initial routes...")
        rg = RouteGenerator(net_file)
        routes_file = rg.generate_routes(
            os.path.join(self.network_dir, 'routes.rou.xml'),
            num_vehicles=100,
            emergency_ratio=0.08  # 8% emergency vehicles
        )
        
        self.route_generator = rg
        
        # Create main simulation configuration
        config = ET.Element('configuration')
        
        # Input files
        input_elem = ET.SubElement(config, 'input')
        net_elem = ET.SubElement(input_elem, 'net-file')
        net_elem.set('value', 'grid.net.xml')
        route_elem = ET.SubElement(input_elem, 'route-files')
        route_elem.set('value', 'routes.rou.xml')
        add_elem = ET.SubElement(input_elem, 'additional-files')
        add_elem.set('value', 'vtypes.add.xml,buildings.poly.xml,pois.add.xml')
        
        # Time settings
        time_elem = ET.SubElement(config, 'time')
        begin_elem = ET.SubElement(time_elem, 'begin')
        begin_elem.set('value', '0')
        
        # GUI settings
        gui_settings = ET.SubElement(config, 'gui_only')
        gui_settings_file = ET.SubElement(gui_settings, 'gui-settings-file')
        gui_settings_file.set('value', 'gui-settings.xml')
        
        # Processing options for better simulation
        processing = ET.SubElement(config, 'processing')
        
        # Collision detection
        collision_action = ET.SubElement(processing, 'collision.action')
        collision_action.set('value', 'warn')
        
        # Route handling
        rerouting = ET.SubElement(processing, 'device.rerouting.probability')
        rerouting.set('value', '0.1')
        
        # Traffic light handling
        tls_settings = ET.SubElement(processing, 'tls.all-off')
        tls_settings.set('value', 'false')
        
        # Output settings for logging (optional, skip if causing issues)
        
        tree = ET.ElementTree(config)
        tree.write(self.config_file, encoding='utf-8', xml_declaration=True)
        
        self._validate_network_files()
        
        print(f"✓ Enhanced configuration created: {self.config_file}")
        return self.config_file
    
    def _validate_network_files(self):
        """Validate all required network files exist"""
        required_files = [
            self.config_file,
            os.path.join(self.network_dir, 'grid.net.xml'),
            os.path.join(self.network_dir, 'routes.rou.xml'),
            os.path.join(self.network_dir, 'vtypes.add.xml'),
            os.path.join(self.network_dir, 'gui-settings.xml'),
            os.path.join(self.network_dir, 'buildings.poly.xml'),
            os.path.join(self.network_dir, 'pois.add.xml')
        ]
        
        print("\n📋 Validating enhanced network files:")
        all_valid = True
        for file_path in required_files:
            exists = os.path.exists(file_path)
            status = "✓" if exists else "✗"
            print(f"  {status} {file_path}")
            if not exists:
                all_valid = False
        
        if all_valid:
            print("✓ All enhanced network files validated successfully\n")
        else:
            raise FileNotFoundError("Some required network files are missing")
    
    def start_sumo(self):
        """Start SUMO with enhanced settings"""
        sumo_binary = 'sumo-gui' if self.gui else 'sumo'
        
        error_log = 'logs/sumo_error.log'
        traci_log = 'logs/traci_trace.log'
        
        sumo_cmd = [
            sumo_binary,
            '-c', self.config_file,
            '--start',
            '--quit-on-end',
            '--step-length', '1',
            '--collision.action', 'warn',
            '--time-to-teleport', '300',
            '--pedestrian.model', 'striping',
            '--lateral-resolution', '0.8',
            '--log', error_log,
            '--error-log', error_log,
            '--message-log', error_log,
            '--no-warnings', 'false',
            '--gui-settings-file', os.path.join(self.network_dir, 'gui-settings.xml')
        ]
        
        print(f"🚀 Starting enhanced SUMO with command: {' '.join(sumo_cmd)}")
        print(f"📝 Error log will be written to: {error_log}")
        print(f"📝 TraCI trace will be written to: {traci_log}")
        
        try:
            traci.start(sumo_cmd, traceFile=traci_log)
            print("✓ Enhanced SUMO started successfully")
            print(f"  Traffic lights found: {len(traci.trafficlight.getIDList())}")
            print(f"  Emergency vehicles configured: ambulance, police, firetruck")
        except Exception as e:
            print(f"\n✗ Error starting SUMO: {e}")
            if os.path.exists(error_log):
                print(f"\n📄 Last 20 lines of {error_log}:")
                with open(error_log, 'r') as f:
                    lines = f.readlines()
                    print(''.join(lines[-20:]))
            raise
    
    def initialize_controller(self):
        """Initialize traffic controller with enhanced features"""
        tls_ids = traci.trafficlight.getIDList()
        print(f"🚦 Found {len(tls_ids)} traffic lights: {tls_ids}")
        
        if self.mode == 'rl':
            self.controller = DQNAgent(tls_ids)
            model_path = 'models/dqn_model.pth'
            if os.path.exists(model_path):
                self.controller.load_model(model_path)
                print("✓ Loaded existing DQN model")
        else:
            self.controller = RuleBasedController(tls_ids)
        
        print(f"✓ Initialized {self.mode} controller with emergency vehicle priority")
    
    def spawn_vehicle(self):
        """Enhanced vehicle spawning with proper emergency vehicle handling"""
        current_time = traci.simulation.getTime()
        
        # Check if it's time to spawn based on vehicle rate
        if current_time - self.last_spawn_time < self.spawn_interval:
            return
        
        try:
            edge_ids, vtype = self.route_generator.generate_continuous_traffic(
                vehicle_rate=self.read_vehicle_rate()
            )
            
            veh_id = f'dyn_veh_{self.vehicle_counter}'
            self.vehicle_counter += 1
            
            # Enhanced spawning for emergency vehicles
            if vtype in ['ambulance', 'police', 'firetruck']:
                print(f"🚨 Spawning emergency vehicle: {vtype} {veh_id}")
                traci.vehicle.add(veh_id, '', typeID=vtype, departLane='first', 
                                departSpeed='max', departPos='base')
            else:
                traci.vehicle.add(veh_id, '', typeID=vtype, departLane='best', 
                                departSpeed='max')
            
            traci.vehicle.setRoute(veh_id, edge_ids)
            
            # Set special properties for emergency vehicles
            if vtype in ['ambulance', 'police', 'firetruck']:
                traci.vehicle.setSpeedMode(veh_id, 0)  # Ignore speed limits
                traci.vehicle.setLaneChangeMode(veh_id, 0)  # Aggressive lane changing
            
            self.last_spawn_time = current_time
            
        except Exception as e:
            print(f"Error spawning vehicle: {e}")
    
    def update_metrics(self):
        """Enhanced metrics update with emergency vehicle tracking"""
        metrics = self.controller.update_metrics()
        
        # Calculate enhanced metrics
        all_vehicles = traci.vehicle.getIDList()
        avg_wait = metrics['total_waiting_time'] / max(len(all_vehicles), 1)
        
        sim_time_minutes = max(traci.simulation.getTime() / 60, 1)
        throughput = metrics['total_vehicles_passed'] / sim_time_minutes
        
        # Enhanced queue data
        queue_data = {}
        for tls_id in self.controller.tls_ids:
            try:
                queue_lengths, _, _ = self.controller.get_lane_data(tls_id)
                for lane, queue in queue_lengths.items():
                    queue_data[lane] = queue
            except Exception as e:
                print(f"Error getting queue data for {tls_id}: {e}")
        
        # Enhanced metrics output
        metrics_output = {
            'avg_waiting_time': avg_wait,
            'throughput': throughput,
            'total_vehicles': len(all_vehicles),
            'emergency_vehicles': metrics['emergency_vehicles'],
            'regular_vehicles': metrics['regular_vehicles'],
            'queue_lengths': queue_data,
            'emergency_vehicle_list': metrics['emergency_vehicle_list']
        }
        
        # Write enhanced metrics
        with open('dashboard/metrics.json', 'w') as f:
            json.dump(metrics_output, f, indent=2)
        
        # Save RL training stats if applicable
        if isinstance(self.controller, DQNAgent):
            with open('dashboard/training_stats.json', 'w') as f:
                json.dump(self.controller.training_stats, f, indent=2)
    
    def read_vehicle_rate(self):
        """Read vehicle spawn rate from dashboard"""
        try:
            with open('dashboard/vehicle_rate.txt', 'r') as f:
                rate = int(f.read().strip())
                # Convert rate to spawn interval
                self.spawn_interval = max(0.5, 60 / max(rate, 1))
                return rate
        except:
            return 50
    
    def read_control_mode(self):
        """Read control mode from dashboard"""
        try:
            with open('dashboard/control_mode.txt', 'r') as f:
                mode = f.read().strip()
                return 'rl' if mode == 'RL-based' else 'rule'
        except:
            return self.mode
    
    def run(self):
        """Run enhanced traffic simulation"""
        self.generate_config_files()
        self.start_sumo()
        self.initialize_controller()
        
        print("\n🏁 Starting enhanced simulation with emergency vehicles...\n")
        step = 0
        
        try:
            while traci.simulation.getMinExpectedNumber() > 0 or step < 7200:  # 2 hours
                try:
                    traci.simulationStep()
                except traci.exceptions.FatalTraCIError as e:
                    print(f"\n✗ FATAL TraCI Error at step {step}: {e}")
                    print("Check logs/sumo_error.log and logs/traci_trace.log for details")
                    raise
                
                # Check for mode changes
                new_mode = self.read_control_mode()
                if new_mode != self.mode:
                    print(f"🔄 Switching mode from {self.mode} to {new_mode}")
                    self.mode = new_mode
                    self.initialize_controller()
                
                # Update RL agent if applicable
                if isinstance(self.controller, DQNAgent):
                    self.controller.update_throughput()
                
                # Traffic light control with emergency priority
                for tls_id in self.controller.tls_ids:
                    try:
                        phase = self.controller.decide_phase(tls_id)
                        self.controller.set_phase(tls_id, phase)
                    except Exception as e:
                        print(f"Error controlling traffic light {tls_id}: {e}")
                
                # RL training
                if isinstance(self.controller, DQNAgent) and step % 10 == 0:
                    loss = self.controller.replay()
                    if loss and step % 100 == 0:
                        print(f"Step {step}: RL Loss = {loss:.4f}, ε = {self.controller.epsilon:.3f}")
                
                # Spawn new vehicles based on rate
                if step % 5 == 0:  # Check every 5 steps
                    self.spawn_vehicle()
                
                # Update metrics
                if step % 10 == 0:  # Update every 10 steps
                    self.update_metrics()
                
                # Progress reporting
                if step % 300 == 0:  # Every 5 minutes
                    metrics = self.controller.metrics
                    print(f"⏱️  Step {step}: "
                          f"Vehicles: {metrics.get('emergency_vehicles', 0)} emergency, "
                          f"{metrics.get('regular_vehicles', 0)} regular | "
                          f"Avg Wait: {metrics['total_waiting_time'] / max(len(traci.vehicle.getIDList()), 1):.1f}s")
                
                step += 1
                
        except KeyboardInterrupt:
            print("\n🛑 Simulation interrupted by user")
        except Exception as e:
            print(f"\n❌ Simulation error: {e}")
            raise
        finally:
            # Save final model if RL
            if isinstance(self.controller, DQNAgent):
                model_path = 'models/dqn_model.pth'
                self.controller.save_model(model_path)
                print(f"💾 RL model saved to {model_path}")
            
            # Close simulation
            try:
                traci.close()
                print("✓ SUMO simulation closed")
            except:
                pass

def main():
    """Main function with enhanced argument parsing"""
    parser = argparse.ArgumentParser(description='Enhanced Traffic Signal Control Simulation')
    parser.add_argument('--mode', choices=['rule', 'rl'], default='rule',
                       help='Control mode: rule-based or RL-based')
    parser.add_argument('--gui', action='store_true', default=True,
                       help='Run with SUMO GUI')
    parser.add_argument('--no-gui', action='store_true',
                       help='Run without GUI (faster)')
    
    args = parser.parse_args()
    
    gui = not args.no_gui
    
    print("🚦 Enhanced Traffic Signal Control Simulation")
    print("=" * 50)
    print(f"Mode: {args.mode.upper()}")
    print(f"GUI: {'Enabled' if gui else 'Disabled'}")
    print(f"Features: Emergency vehicles, 3D visualization, Pedestrians")
    print("=" * 50)
    
    simulation = TrafficSimulation(mode=args.mode, gui=gui)
    simulation.run()

if __name__ == "__main__":
    main()
