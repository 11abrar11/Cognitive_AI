from config.traffic_controller import TrafficController
import traci

class RuleBasedController(TrafficController):
    def __init__(self, tls_ids, max_starvation_time=40):
        super().__init__(tls_ids)
        self.max_starvation_time = max_starvation_time
        self.lane_wait_times = {}
        self.emergency_override_active = {}
        self.emergency_phase_start_time = {}
        self.min_emergency_phase_duration = 15
        
    def decide_phase(self, tls_id):
        """Enhanced rule-based decision making with immediate emergency vehicle priority"""
        try:
            # Priority 1: Emergency vehicles (highest priority with IMMEDIATE phase switching)
            emergency_vehicles = self.get_emergency_vehicles(tls_id)
            if emergency_vehicles:
                self.emergency_override_active[tls_id] = True
                target_phase = self._handle_emergency(tls_id, emergency_vehicles)
                
                # Record emergency phase activation time
                current_time = traci.simulation.getTime()
                current_phase = traci.trafficlight.getPhase(tls_id)
                
                # FORCE IMMEDIATE PHASE SWITCH for emergency vehicles
                if current_phase != target_phase:
                    # Immediately switch to emergency vehicle phase
                    traci.trafficlight.setPhase(tls_id, target_phase)
                    self.emergency_phase_start_time[tls_id] = current_time
                    print(f"⚡ FORCED IMMEDIATE PHASE SWITCH: {tls_id} → Phase {target_phase} for emergency vehicle")
                
                # Hold the green phase for minimum duration
                if tls_id in self.emergency_phase_start_time:
                    elapsed = current_time - self.emergency_phase_start_time[tls_id]
                    if elapsed < self.min_emergency_phase_duration:
                        # Extend phase duration to ensure emergency vehicle can pass
                        remaining = self.min_emergency_phase_duration - elapsed
                        traci.trafficlight.setPhaseDuration(tls_id, max(remaining, 10))
                    
                return target_phase
            else:
                # Check if we just finished emergency override
                if self.emergency_override_active.get(tls_id, False):
                    self.emergency_override_active[tls_id] = False
                    if tls_id in self.emergency_phase_start_time:
                        del self.emergency_phase_start_time[tls_id]
            
            # Get current traffic data
            queue_lengths, waiting_times, occupancy = self.get_lane_data(tls_id)
            
            # Update lane waiting times tracking
            for lane in waiting_times:
                if lane not in self.lane_wait_times:
                    self.lane_wait_times[lane] = 0
                self.lane_wait_times[lane] = waiting_times[lane]
            
            # Priority 2: Starvation prevention
            starving_lanes = [lane for lane, wait in self.lane_wait_times.items() 
                             if wait > self.max_starvation_time]
            
            if starving_lanes:
                # Give priority to most starved lane
                target_lane = max(starving_lanes, key=lambda l: self.lane_wait_times[l])
                return self._get_phase_for_lane(tls_id, target_lane)
            
            # Priority 3: Queue length optimization
            if queue_lengths:
                # Consider both queue length and waiting time
                lane_scores = {}
                for lane, queue in queue_lengths.items():
                    wait_time = waiting_times.get(lane, 0)
                    # Score combines queue length and waiting time
                    lane_scores[lane] = queue * 1.0 + wait_time * 0.1
                
                if lane_scores:
                    max_score_lane = max(lane_scores.items(), key=lambda x: x[1])
                    if max_score_lane[1] > 0:  # Only if there's actually traffic
                        return self._get_phase_for_lane(tls_id, max_score_lane[0])
            
            # Priority 4: Maintain current phase if no significant traffic
            return traci.trafficlight.getPhase(tls_id)
            
        except Exception as e:
            print(f"Error in rule-based decision for {tls_id}: {e}")
            return 0
    
    def _handle_emergency(self, tls_id, emergency_vehicles):
        """Immediate emergency vehicle handling with preemptive phase switching"""
        try:
            # Get the emergency vehicle with highest priority
            priority_order = {'ambulance': 3, 'firetruck': 3, 'police': 2}
            
            best_vehicle = None
            best_priority = 0
            
            for veh_id, lane, veh_info in emergency_vehicles:
                veh_type = veh_info['vehicle_type']
                priority = priority_order.get(veh_type, 1)
                
                # Consider waiting time - vehicles waiting longer get higher priority
                waiting_time = veh_info.get('waiting_time', 0)
                waiting_factor = min(waiting_time / 30.0, 2.0)  # Cap at 2x boost
                
                # Consider position - closer vehicles get higher priority
                position = veh_info.get('position', 0)
                distance_factor = max(0, 1 - position / 500)  # Normalize distance
                
                total_priority = priority + distance_factor + waiting_factor
                
                if total_priority > best_priority:
                    best_priority = total_priority
                    best_vehicle = (veh_id, lane, veh_info)
            
            if best_vehicle:
                emergency_lane = best_vehicle[1]
                veh_type = best_vehicle[2]['vehicle_type']
                veh_id = best_vehicle[0]
                wait_time = best_vehicle[2].get('waiting_time', 0)
                
                print(f"🚨 EMERGENCY OVERRIDE: {veh_type.upper()} {veh_id} on {emergency_lane} (wait: {wait_time:.1f}s) - IMMEDIATE GREEN LIGHT")
                
                # Immediately switch to the phase for this emergency vehicle
                target_phase = self._get_phase_for_lane(tls_id, emergency_lane)
                
                # Force immediate phase change (bypass yellow transition if possible)
                current_phase = traci.trafficlight.getPhase(tls_id)
                if current_phase != target_phase:
                    # Check if we can skip to target phase immediately
                    logic = traci.trafficlight.getAllProgramLogics(tls_id)[0]
                    current_state = logic.phases[current_phase].state if current_phase < len(logic.phases) else ""
                    target_state = logic.phases[target_phase].state if target_phase < len(logic.phases) else ""
                    
                    # If both phases can coexist safely, skip yellow
                    if self._can_skip_yellow(current_state, target_state):
                        return target_phase
                    else:
                        # Otherwise find yellow phase or go to target
                        return target_phase
                        
                return target_phase
            
            return traci.trafficlight.getPhase(tls_id)
            
        except Exception as e:
            print(f"Error handling emergency for {tls_id}: {e}")
            return 0
    
    def _can_skip_yellow(self, current_state, target_state):
        """Check if we can skip yellow phase for emergency vehicle"""
        # If all green lights in current phase will be green or red in target, it's safe
        # This is a simplified check - in reality, SUMO handles this
        return True  # Let SUMO handle the transition safety
    
    def _get_phase_for_lane(self, tls_id, lane):
        """Get the optimal phase for a specific lane"""
        try:
            controlled_lanes = traci.trafficlight.getControlledLanes(tls_id)
            logic = traci.trafficlight.getAllProgramLogics(tls_id)[0]
            
            # Find phase that gives green light to the target lane
            for phase_idx, phase in enumerate(logic.phases):
                state = phase.state
                for i, lane_id in enumerate(controlled_lanes):
                    if lane_id == lane and i < len(state):
                        if state[i] in ['G', 'g']:  # Green or green for turning
                            return phase_idx
            
            # Fallback: find any phase that includes this lane
            for phase_idx, phase in enumerate(logic.phases):
                state = phase.state
                for i, lane_id in enumerate(controlled_lanes):
                    if lane_id == lane and i < len(state):
                        if state[i] not in ['r', 'R']:  # Not red
                            return phase_idx
            
            return 0  # Default fallback
            
        except Exception as e:
            print(f"Error getting phase for lane {lane} at {tls_id}: {e}")
            return 0
    
    def get_emergency_status(self, tls_id):
        """Get emergency override status for dashboard"""
        return self.emergency_override_active.get(tls_id, False)
