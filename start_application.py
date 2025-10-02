#!/usr/bin/env python3
"""
Enhanced Traffic Signal Control Application Launcher
Starts both the simulation and dashboard simultaneously
"""

import subprocess
import threading
import time
import os
import sys
import signal
import argparse

class ApplicationLauncher:
    def __init__(self):
        self.dashboard_process = None
        self.simulation_process = None
        self.running = True
        
    def start_dashboard(self):
        """Start the Streamlit dashboard"""
        print("🖥️  Starting dashboard...")
        try:
            # Ensure streamlit config directory exists
            os.makedirs('.streamlit', exist_ok=True)
            
            self.dashboard_process = subprocess.Popen([
                'streamlit', 'run', 'dashboard/app.py',
                '--server.port', '5000',
                '--server.address', '0.0.0.0',
                '--server.headless', 'true'
            ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            
            # Give dashboard time to start
            time.sleep(3)
            
            if self.dashboard_process.poll() is None:
                print("✅ Dashboard started successfully on http://localhost:5000")
            else:
                print("❌ Dashboard failed to start")
                stdout, stderr = self.dashboard_process.communicate(timeout=5)
                print(f"Dashboard stderr: {stderr}")
                
        except Exception as e:
            print(f"❌ Error starting dashboard: {e}")
    
    def start_simulation(self, mode='rule', gui=True):
        """Start the traffic simulation"""
        print(f"🚦 Starting simulation (mode: {mode}, gui: {gui})...")
        try:
            cmd = ['python3', 'run.py', '--mode', mode]
            if not gui:
                cmd.append('--no-gui')
            
            self.simulation_process = subprocess.Popen(
                cmd, 
                stdout=subprocess.PIPE, 
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Give simulation time to start
            time.sleep(5)
            
            if self.simulation_process.poll() is None:
                print("✅ Simulation started successfully")
            else:
                print("❌ Simulation failed to start")
                stdout, stderr = self.simulation_process.communicate(timeout=5)
                print(f"Simulation stderr: {stderr}")
                
        except Exception as e:
            print(f"❌ Error starting simulation: {e}")
    
    def monitor_processes(self):
        """Monitor both processes and restart if needed"""
        while self.running:
            try:
                # Check dashboard
                if self.dashboard_process and self.dashboard_process.poll() is not None:
                    print("⚠️  Dashboard process ended, restarting...")
                    self.start_dashboard()
                
                # Check simulation
                if self.simulation_process and self.simulation_process.poll() is not None:
                    print("ℹ️  Simulation process ended")
                
                time.sleep(5)  # Check every 5 seconds
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"❌ Error in monitoring: {e}")
                time.sleep(5)
    
    def stop_processes(self):
        """Gracefully stop all processes"""
        print("\n🛑 Stopping all processes...")
        self.running = False
        
        # Stop simulation
        if self.simulation_process:
            try:
                self.simulation_process.terminate()
                self.simulation_process.wait(timeout=10)
                print("✅ Simulation stopped")
            except:
                try:
                    self.simulation_process.kill()
                    print("🔨 Simulation force killed")
                except:
                    pass
        
        # Stop dashboard
        if self.dashboard_process:
            try:
                self.dashboard_process.terminate()
                self.dashboard_process.wait(timeout=10)
                print("✅ Dashboard stopped")
            except:
                try:
                    self.dashboard_process.kill()
                    print("🔨 Dashboard force killed")
                except:
                    pass
    
    def run(self, mode='rule', gui=True, auto_start_sim=False):
        """Run the complete application"""
        
        def signal_handler(signum, frame):
            print(f"\n📡 Received signal {signum}")
            self.stop_processes()
            sys.exit(0)
        
        # Register signal handlers
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        print("🚀 Starting Enhanced Traffic Signal Control System")
        print("=" * 60)
        print(f"🎯 Mode: {mode.upper()}")
        print(f"🖼️  GUI: {'Enabled' if gui else 'Disabled'}")
        print(f"🔧 Auto-start simulation: {'Yes' if auto_start_sim else 'No'}")
        print("=" * 60)
        
        try:
            # Start dashboard first
            self.start_dashboard()
            
            # Start simulation if requested
            if auto_start_sim:
                time.sleep(2)  # Let dashboard settle
                self.start_simulation(mode=mode, gui=gui)
            
            print("\n📊 Application Status:")
            print(f"   Dashboard: http://localhost:5000")
            print(f"   Simulation: {'Running' if auto_start_sim else 'Start from dashboard'}")
            print("\n💡 Usage:")
            print("   - Access the dashboard at http://localhost:5000")
            print("   - Use dashboard controls to start/stop simulation")
            print("   - Switch between Rule-based and RL-based control")
            print("   - Adjust vehicle spawn rates in real-time")
            print("   - Monitor emergency vehicles and traffic metrics")
            print("\n🛑 Press Ctrl+C to stop the application")
            
            # Start monitoring
            monitor_thread = threading.Thread(target=self.monitor_processes, daemon=True)
            monitor_thread.start()
            
            # Keep main thread alive
            while self.running:
                time.sleep(1)
                
        except KeyboardInterrupt:
            print("\n👋 Application interrupted by user")
        except Exception as e:
            print(f"\n❌ Application error: {e}")
        finally:
            self.stop_processes()

def main():
    """Main launcher function"""
    parser = argparse.ArgumentParser(
        description='Enhanced Traffic Signal Control Application Launcher',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                          # Start dashboard only
  %(prog)s --auto-start --mode rl   # Start with RL simulation
  %(prog)s --no-gui --auto-start    # Start headless simulation
        """
    )
    
    parser.add_argument('--mode', choices=['rule', 'rl'], default='rule',
                       help='Default control mode (rule-based or RL-based)')
    parser.add_argument('--gui', action='store_true', default=True,
                       help='Enable SUMO GUI (default: enabled)')
    parser.add_argument('--no-gui', action='store_true',
                       help='Disable SUMO GUI for faster execution')
    parser.add_argument('--auto-start', action='store_true',
                       help='Automatically start simulation with dashboard')
    
    args = parser.parse_args()
    
    # Handle GUI arguments
    gui = not args.no_gui if args.no_gui else args.gui
    
    # Create and run launcher
    launcher = ApplicationLauncher()
    launcher.run(
        mode=args.mode,
        gui=gui,
        auto_start_sim=args.auto_start
    )

if __name__ == "__main__":
    main()
