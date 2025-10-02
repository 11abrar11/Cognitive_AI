import random
import xml.etree.ElementTree as ET
import os
import numpy as np

class RouteGenerator:
    def __init__(self, net_file):
        self.net_file = net_file
        self.edge_ids = self._extract_edge_ids()
        self.sumolib_net = None
        self.emergency_spawn_probability = 0.08  # Increased from 0.05
        
    def _extract_edge_ids(self):
        """Extract edge IDs from network file"""
        tree = ET.parse(self.net_file)
        root = tree.getroot()
        edges = [edge.get('id') for edge in root.findall('edge') 
                if ':' not in edge.get('id')]
        return edges
    
    def _get_sumolib_net(self):
        """Get sumolib network object with caching"""
        if self.sumolib_net is None:
            try:
                import sumolib
                self.sumolib_net = sumolib.net.readNet(self.net_file)
            except ImportError:
                print("Warning: sumolib not available, using simplified routing")
                return None
        return self.sumolib_net
    
    def generate_routes(self, output_file, num_vehicles=100, emergency_ratio=0.08):
        """Generate route file with enhanced emergency vehicle spawning"""
        routes = ET.Element('routes', xmlns__xsi="http://www.w3.org/2001/XMLSchema-instance",
                           xsi__noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/routes_file.xsd")
        
        emergency_count = 0
        
        for i in range(num_vehicles):
            # Determine vehicle type with enhanced emergency probability
            if random.random() < emergency_ratio:
                vtype = random.choice(['ambulance', 'police', 'firetruck'])
                emergency_count += 1
            else:
                vtype = random.choice(['car', 'car', 'car', 'bus', 'bike'])  # Weighted towards cars
            
            edge_list, actual_vtype = self.generate_dynamic_route(vtype)
            
            if len(edge_list) >= 2:
                vehicle = ET.SubElement(routes, 'vehicle')
                vehicle.set('id', f'veh_{i}')
                vehicle.set('type', actual_vtype)
                
                # Staggered departure times
                depart_time = i * random.uniform(1.5, 3.0)  # More realistic intervals
                vehicle.set('depart', f'{depart_time:.1f}')
                vehicle.set('departLane', 'best')
                vehicle.set('departSpeed', 'max')
                
                # Enhanced attributes for emergency vehicles
                if actual_vtype in ['ambulance', 'police', 'firetruck']:
                    vehicle.set('departPos', 'random')
                    vehicle.set('arrivalPos', 'max')
                    vehicle.set('speedFactor', '1.2')  # Faster than normal traffic
                
                route = ET.SubElement(vehicle, 'route')
                route.set('edges', ' '.join(edge_list))
        
        tree = ET.ElementTree(routes)
        tree.write(output_file, encoding='utf-8', xml_declaration=True)
        
        print(f"Routes generated: {output_file}")
        print(f"Emergency vehicles: {emergency_count}/{num_vehicles} ({emergency_count/num_vehicles*100:.1f}%)")
        return output_file
    
    def generate_dynamic_route(self, vtype, min_edges=3, max_edges=8):
        """Generate dynamic route with improved emergency vehicle handling"""
        net = self._get_sumolib_net()
        
        # Enhanced emergency vehicle logic
        if random.random() < self.emergency_spawn_probability:
            emergency_types = ['ambulance', 'police', 'firetruck']
            if vtype in emergency_types:
                actual_vtype = vtype
            else:
                actual_vtype = random.choice(emergency_types)
        else:
            actual_vtype = vtype
        
        # Select start edge (prefer edge nodes for entry/exit)
        start_edge = random.choice(self.edge_ids)
        route = [start_edge]
        
        # Adjust route length based on vehicle type
        if actual_vtype in ['ambulance', 'police', 'firetruck']:
            # Emergency vehicles: longer routes across the city
            num_edges = random.randint(max_edges - 2, max_edges + 2)
        else:
            num_edges = random.randint(min_edges, max_edges)
        
        current_edge_id = start_edge
        
        # Build route using network connectivity
        for _ in range(num_edges - 1):
            if net is not None:
                try:
                    current_edge = net.getEdge(current_edge_id)
                    outgoing = list(current_edge.getOutgoing())
                    
                    if not outgoing:
                        break
                    
                    # Avoid immediate U-turns
                    if len(route) > 1:
                        prev_edge_id = route[-2]
                        outgoing = [e for e in outgoing if e.getID() != prev_edge_id]
                    
                    if not outgoing:
                        outgoing = list(current_edge.getOutgoing())
                    
                    if outgoing:
                        # For emergency vehicles, prefer main roads
                        if actual_vtype in ['ambulance', 'police', 'firetruck']:
                            # Prefer edges with higher priority (main roads)
                            weights = []
                            for edge in outgoing:
                                try:
                                    # Prefer higher capacity edges
                                    lanes = edge.getLaneNumber()
                                    priority = edge.getPriority()
                                    weight = lanes * priority
                                    weights.append(weight)
                                except:
                                    weights.append(1)
                            
                            if weights and max(weights) > 0:
                                # Weighted selection favoring main roads
                                weights = np.array(weights)
                                weights = weights / weights.sum()
                                next_edge = np.random.choice(outgoing, p=weights)
                            else:
                                next_edge = random.choice(outgoing)
                        else:
                            next_edge = random.choice(outgoing)
                        
                        next_edge_id = next_edge.getID()
                        
                        if next_edge_id not in route:
                            route.append(next_edge_id)
                            current_edge_id = next_edge_id
                        else:
                            break
                    else:
                        break
                except Exception as e:
                    print(f"Error in route generation: {e}")
                    break
            else:
                # Fallback without sumolib
                available_edges = [e for e in self.edge_ids if e not in route]
                if available_edges:
                    next_edge = random.choice(available_edges)
                    route.append(next_edge)
                    current_edge_id = next_edge
                else:
                    break
        
        # Ensure minimum route length
        if len(route) < 2:
            route = random.sample(self.edge_ids, min(len(self.edge_ids), 3))
        
        return route, actual_vtype
    
    def generate_continuous_traffic(self, vehicle_rate=50):
        """Generate single vehicle for continuous spawning"""
        # Determine vehicle type based on rate
        emergency_prob = 0.08 if vehicle_rate > 30 else 0.05
        
        if random.random() < emergency_prob:
            vtype = random.choice(['ambulance', 'police', 'firetruck'])
        else:
            vtype = random.choices(
                ['car', 'bus', 'bike'], 
                weights=[0.7, 0.2, 0.1]  # Realistic distribution
            )[0]
        
        edge_list, actual_vtype = self.generate_dynamic_route(vtype)
        
        return edge_list, actual_vtype
