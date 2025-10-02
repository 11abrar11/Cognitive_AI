import xml.etree.ElementTree as ET
import os
import random
import math

def create_urban_elements(network_dir='network'):
    """Create additional urban elements: buildings, trees, pedestrians"""
    
    # Create buildings
    create_buildings(network_dir)
    
    # Create points of interest (trees, streetlights, etc.)
    create_pois(network_dir)
    
    # Create pedestrian infrastructure
    create_pedestrian_areas(network_dir)
    
    print("Urban elements created: buildings, trees, pedestrian areas")

def create_buildings(network_dir):
    """Generate enhanced 3D buildings around the network"""
    buildings_file = os.path.join(network_dir, 'buildings.poly.xml')
    
    root = ET.Element('polygons', xmlns__xsi="http://www.w3.org/2001/XMLSchema-instance",
                     xsi__noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/polygons_file.xsd")
    
    # Grid parameters
    spacing = 250
    building_types = [
        {'height': 12, 'color': '0.85,0.85,0.90', 'type': 'residential_low'},
        {'height': 18, 'color': '0.80,0.82,0.88', 'type': 'residential_mid'},
        {'height': 25, 'color': '0.75,0.78,0.85', 'type': 'residential_high'},
        {'height': 20, 'color': '0.65,0.70,0.80', 'type': 'commercial'},
        {'height': 30, 'color': '0.55,0.60,0.75', 'type': 'commercial_high'},
        {'height': 35, 'color': '0.45,0.50,0.70', 'type': 'office'},
        {'height': 45, 'color': '0.40,0.45,0.68', 'type': 'office_tower'},
        {'height': 8, 'color': '0.90,0.85,0.75', 'type': 'retail'},
        {'height': 15, 'color': '0.70,0.75,0.70', 'type': 'mixed_use'}
    ]
    
    building_id = 0
    
    # Create buildings in grid cells (avoiding the center intersection area)
    for row in range(4):
        for col in range(4):
            # Center of each grid cell
            center_x = col * spacing + spacing/2
            center_y = row * spacing + spacing/2
            
            # Don't skip any cells - just place buildings carefully
            # (Buildings will be offset from road centers anyway)
            
            # Create 3-5 buildings per cell with better variety
            num_buildings = random.randint(3, 5)
            
            for i in range(num_buildings):
                building_type = random.choice(building_types)
                
                # Random position within cell (avoiding roads)
                offset_x = random.uniform(-75, 75)
                offset_y = random.uniform(-75, 75)
                
                x = center_x + offset_x
                y = center_y + offset_y
                
                # Building dimensions with more variety
                width = random.uniform(18, 45)
                depth = random.uniform(15, 40)
                height = building_type['height'] + random.uniform(-3, 8)
                
                # Create building polygon
                poly = ET.SubElement(root, 'poly')
                poly.set('id', f'building_{building_id}')
                poly.set('type', building_type['type'])
                poly.set('color', building_type['color'])
                poly.set('fill', '1')
                poly.set('layer', '1')
                poly.set('height', str(height))
                
                # Building corners
                corners = [
                    f"{x - width/2},{y - depth/2}",
                    f"{x + width/2},{y - depth/2}",
                    f"{x + width/2},{y + depth/2}",
                    f"{x - width/2},{y + depth/2}"
                ]
                poly.set('shape', ' '.join(corners))
                
                building_id += 1
    
    # Add landmark buildings with enhanced designs
    landmarks = [
        {'x': 125, 'y': 125, 'width': 70, 'depth': 50, 'height': 55, 'color': '0.25,0.35,0.85', 'name': 'city_hall'},
        {'x': 375, 'y': 375, 'width': 60, 'depth': 60, 'height': 40, 'color': '0.85,0.25,0.25', 'name': 'hospital'},
        {'x': 125, 'y': 375, 'width': 50, 'depth': 35, 'height': 18, 'color': '0.25,0.85,0.25', 'name': 'park_pavilion'},
        {'x': 625, 'y': 125, 'width': 55, 'depth': 55, 'height': 65, 'color': '0.35,0.35,0.75', 'name': 'office_tower'},
        {'x': 625, 'y': 625, 'width': 45, 'depth': 40, 'height': 25, 'color': '0.75,0.60,0.25', 'name': 'shopping_center'}
    ]
    
    for landmark in landmarks:
        poly = ET.SubElement(root, 'poly')
        poly.set('id', landmark['name'])
        poly.set('type', 'landmark')
        poly.set('color', landmark['color'])
        poly.set('fill', '1')
        poly.set('layer', '2')
        poly.set('height', str(landmark['height']))
        
        x, y = landmark['x'], landmark['y']
        w, d = landmark['width'], landmark['depth']
        corners = [
            f"{x - w/2},{y - d/2}",
            f"{x + w/2},{y - d/2}",
            f"{x + w/2},{y + d/2}",
            f"{x - w/2},{y + d/2}"
        ]
        poly.set('shape', ' '.join(corners))
    
    tree = ET.ElementTree(root)
    tree.write(buildings_file, encoding='utf-8', xml_declaration=True)
    print(f"Buildings generated: {buildings_file}")

def create_traffic_lights_pois(root, spacing):
    """Create professional traffic light POIs at intersections"""
    poi_id = 5000  # Start from high number to avoid conflicts
    
    # Add traffic lights at each intersection
    for row in range(1, 3):
        for col in range(1, 3):
            x = col * spacing
            y = row * spacing
            
            # Create traffic light poles at four corners of intersection
            corners = [
                (-12, -12, 'NW'),  # Northwest corner
                (12, -12, 'NE'),   # Northeast corner
                (12, 12, 'SE'),    # Southeast corner
                (-12, 12, 'SW')    # Southwest corner
            ]
            
            for offset_x, offset_y, direction in corners:
                # Traffic light pole (gray)
                pole = ET.SubElement(root, 'poi')
                pole.set('id', f'tl_pole_{poi_id}')
                pole.set('type', 'traffic_light_pole')
                pole.set('x', str(x + offset_x))
                pole.set('y', str(y + offset_y))
                pole.set('color', '0.3,0.3,0.3')  # Dark gray
                pole.set('layer', '3')
                pole.set('width', '0.4')
                pole.set('height', '5.0')
                poi_id += 1
                
                # Traffic light signal heads (multiple for each direction)
                signal_positions = [
                    (0, 0, 4.5),    # Main signal
                ]
                
                for sig_x, sig_y, sig_h in signal_positions:
                    signal = ET.SubElement(root, 'poi')
                    signal.set('id', f'tl_signal_{poi_id}')
                    signal.set('type', 'traffic_light_signal')
                    signal.set('x', str(x + offset_x + sig_x))
                    signal.set('y', str(y + offset_y + sig_y))
                    signal.set('color', '0.1,0.1,0.1')  # Black signal box
                    signal.set('layer', '4')
                    signal.set('width', '0.3')
                    signal.set('height', str(sig_h))
                    poi_id += 1

def create_pois(network_dir):
    """Create points of interest: trees, streetlights, bus stops, traffic lights"""
    poi_file = os.path.join(network_dir, 'pois.add.xml')
    
    root = ET.Element('additional', xmlns__xsi="http://www.w3.org/2001/XMLSchema-instance",
                     xsi__noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/additional_file.xsd")
    
    spacing = 250
    poi_id = 0
    
    # Add professional traffic lights at intersections first
    create_traffic_lights_pois(root, spacing)
    
    # Trees along roads
    for row in range(4):
        for col in range(3):
            # Horizontal roads
            for side in [-1, 1]:  # Both sides of road
                for tree_pos in range(0, 250, 30):  # Every 30m
                    x = col * spacing + tree_pos
                    y = row * spacing + side * 15  # 15m from road center
                    
                    poi = ET.SubElement(root, 'poi')
                    poi.set('id', f'tree_{poi_id}')
                    poi.set('type', 'tree')
                    poi.set('x', str(x))
                    poi.set('y', str(y))
                    poi.set('color', '0.2,0.8,0.2')
                    poi.set('width', '3')
                    poi.set('height', '8')
                    poi.set('imgFile', 'tree.png')
                    poi_id += 1
    
    for col in range(4):
        for row in range(3):
            # Vertical roads
            for side in [-1, 1]:
                for tree_pos in range(0, 250, 30):
                    x = col * spacing + side * 15
                    y = row * spacing + tree_pos
                    
                    poi = ET.SubElement(root, 'poi')
                    poi.set('id', f'tree_{poi_id}')
                    poi.set('type', 'tree')
                    poi.set('x', str(x))
                    poi.set('y', str(y))
                    poi.set('color', '0.2,0.8,0.2')
                    poi.set('width', '3')
                    poi.set('height', '8')
                    poi.set('imgFile', 'tree.png')
                    poi_id += 1
    
    # Street lights at intersections
    for row in range(1, 3):
        for col in range(1, 3):
            x = col * spacing
            y = row * spacing
            
            # Four street lights per intersection
            for corner in [(-20, -20), (20, -20), (20, 20), (-20, 20)]:
                poi = ET.SubElement(root, 'poi')
                poi.set('id', f'streetlight_{poi_id}')
                poi.set('type', 'streetlight')
                poi.set('x', str(x + corner[0]))
                poi.set('y', str(y + corner[1]))
                poi.set('color', '1,1,0.8')
                poi.set('width', '1')
                poi.set('height', '6')
                poi_id += 1
    
    # Bus stops
    bus_stops = [
        {'x': 125, 'y': 100, 'name': 'North_Station'},
        {'x': 375, 'y': 150, 'name': 'East_Plaza'},
        {'x': 225, 'y': 400, 'name': 'South_Terminal'},
        {'x': 75, 'y': 275, 'name': 'West_Center'}
    ]
    
    for stop in bus_stops:
        poi = ET.SubElement(root, 'poi')
        poi.set('id', stop['name'])
        poi.set('type', 'bus_stop')
        poi.set('x', str(stop['x']))
        poi.set('y', str(stop['y']))
        poi.set('color', '0,0,1')
        poi.set('width', '3')
        poi.set('height', '2')
    
    tree = ET.ElementTree(root)
    tree.write(poi_file, encoding='utf-8', xml_declaration=True)
    print(f"POIs generated: {poi_file}")

def create_pedestrian_areas(network_dir):
    """Create pedestrian crossings and walking areas"""
    ped_file = os.path.join(network_dir, 'pedestrians.rou.xml')
    
    root = ET.Element('routes', xmlns__xsi="http://www.w3.org/2001/XMLSchema-instance",
                     xsi__noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/routes_file.xsd")
    
    # Pedestrian type
    ped_type = ET.SubElement(root, 'vType')
    ped_type.set('id', 'pedestrian')
    ped_type.set('vClass', 'pedestrian')
    ped_type.set('width', '0.6')
    ped_type.set('length', '0.2')
    ped_type.set('height', '1.7')
    ped_type.set('maxSpeed', '2.0')
    ped_type.set('color', '1,0.8,0.4')
    ped_type.set('guiShape', 'pedestrian')
    
    # Generate pedestrian routes
    spacing = 250
    ped_id = 0
    
    # Pedestrians crossing at intersections
    for row in range(1, 3):
        for col in range(1, 3):
            # Create pedestrians crossing in various directions
            for direction in ['north', 'south', 'east', 'west']:
                for i in range(3):  # 3 pedestrians per direction per intersection
                    person = ET.SubElement(root, 'person')
                    person.set('id', f'ped_{ped_id}')
                    person.set('type', 'pedestrian')
                    person.set('depart', str(random.uniform(0, 300)))
                    
                    # Starting position based on direction
                    base_x = col * spacing
                    base_y = row * spacing
                    
                    if direction == 'north':
                        start_x, start_y = base_x + random.uniform(-5, 5), base_y - 50
                        end_x, end_y = base_x + random.uniform(-5, 5), base_y + 50
                    elif direction == 'south':
                        start_x, start_y = base_x + random.uniform(-5, 5), base_y + 50
                        end_x, end_y = base_x + random.uniform(-5, 5), base_y - 50
                    elif direction == 'east':
                        start_x, start_y = base_x - 50, base_y + random.uniform(-5, 5)
                        end_x, end_y = base_x + 50, base_y + random.uniform(-5, 5)
                    else:  # west
                        start_x, start_y = base_x + 50, base_y + random.uniform(-5, 5)
                        end_x, end_y = base_x - 50, base_y + random.uniform(-5, 5)
                    
                    # Walk stage
                    walk = ET.SubElement(person, 'walk')
                    walk.set('from', f"{start_x},{start_y}")
                    walk.set('to', f"{end_x},{end_y}")
                    walk.set('speed', str(random.uniform(1.0, 2.0)))
                    
                    ped_id += 1
    
    tree = ET.ElementTree(root)
    tree.write(ped_file, encoding='utf-8', xml_declaration=True)
    print(f"Pedestrian routes generated: {ped_file}")

def create_3d_gui_settings(network_dir):
    """Create enhanced 3D GUI settings"""
    gui_file = os.path.join(network_dir, 'gui-settings.xml')
    
    root = ET.Element('viewsettings')
    
    # 3D viewing scheme
    scheme = ET.SubElement(root, 'scheme')
    scheme.set('name', 'enhanced_3d')
    
    # Background and viewport
    background = ET.SubElement(scheme, 'background')
    background.set('backgroundColor', '0.82,0.92,1.0')  # Enhanced sky blue
    background.set('showGrid', '0')
    background.set('gridXSize', '50.00')
    background.set('gridYSize', '50.00')
    background.set('backgroundImage', '')  # Clear background
    
    # 3D settings with anti-aliasing
    opengl = ET.SubElement(scheme, 'opengl')
    opengl.set('antialiase', '1')  # Enable anti-aliasing for smooth edges
    opengl.set('dither', '1')  # Enable dithering
    
    # Delay settings for smooth animation (lower = faster but smooth)
    delay = ET.SubElement(scheme, 'delay')
    delay.set('value', '50')  # 50ms delay for smooth animation
    
    # Viewport for optimal 3D view
    viewport = ET.SubElement(scheme, 'viewport')
    viewport.set('zoom', '650.00')  # Better zoom for viewing entire network
    viewport.set('x', '375.00')  # Center of network
    viewport.set('y', '375.00')  # Center of network
    viewport.set('angle', '0.00')  # Top-down view
    viewport.set('centerX', '375.00')
    viewport.set('centerY', '375.00')
    
    # Enhanced edge visualization with lane markings
    edges = ET.SubElement(scheme, 'edges')
    edges.set('laneEdgeMode', '0')  # Show lanes by color
    edges.set('scaleMode', '1')  # Scale by speed
    edges.set('laneShowBorders', '1')  # Show lane borders
    edges.set('showLinkDecals', '1')  # Show turn arrows
    edges.set('showLaneLaneBorders', '1')  # Show lane-to-lane borders
    edges.set('showRails', '1')  # Show rails if present
    edges.set('hideConnectors', '0')  # Show connectors
    edges.set('widthExaggeration', '1.0')  # Standard width
    edges.set('minSize', '1.0')  # Minimum size for visibility
    edges.set('showDirection', '0')  # Don't show direction arrows
    edges.set('showSublanes', '1')  # Show sublanes for better detail
    edges.set('spreadSuperposed', '1')  # Spread superposed edges
    
    # Enhanced vehicle visualization with proper 3D rendering
    vehicles = ET.SubElement(scheme, 'vehicles')
    vehicles.set('vehicleMode', '0')  # Shape mode for 3D models
    vehicles.set('vehicleQuality', '3')  # Maximum quality for best 3D rendering
    vehicles.set('minVehicleSize', '1.5')  # Larger minimum size for visibility
    vehicles.set('vehicleExaggeration', '1.0')  # Standard size (not exaggerated)
    vehicles.set('showBlinker', '1')  # Show turn signals
    vehicles.set('drawMinGap', '0')  # Don't show gap markers
    vehicles.set('showBTRange', '0')  # Don't show bluetooth range
    vehicles.set('showRouteIndex', '0')  # Don't show route index
    vehicles.set('scaleLength', '1')  # Standard length scaling
    vehicles.set('drawReversed', '0')  # Standard direction
    vehicles.set('vehicleName', '0')  # Don't show vehicle names for clarity
    vehicles.set('vehicleText', '0')  # Don't show vehicle text
    vehicles.set('vehicleSize', '0')  # Use actual size
    
    # Junction visualization
    junctions = ET.SubElement(scheme, 'junctions')
    junctions.set('drawLinkTLIndex', '0')
    junctions.set('drawLinkJunctionIndex', '1')
    junctions.set('junctionMode', '0')
    junctions.set('drawCrossingsAndWalkingareas', '1')
    junctions.set('junctionSize', '1.2')
    junctions.set('drawJunctionShape', '1')
    junctions.set('drawJunctionRadius', '1')
    
    # Person/pedestrian visualization
    persons = ET.SubElement(scheme, 'persons')
    persons.set('personMode', '0')
    persons.set('personQuality', '2')
    persons.set('minPersonSize', '1.0')
    persons.set('personExaggeration', '1.0')
    persons.set('showPersonBorders', '0')
    
    # POI visualization
    pois = ET.SubElement(scheme, 'pois')
    pois.set('poiExaggeration', '1.0')
    pois.set('minPOISize', '0.0')
    pois.set('poiDetail', '1')
    pois.set('showPOIBorders', '1')
    
    # Polygon visualization (buildings)
    polys = ET.SubElement(scheme, 'polys')
    polys.set('polyExaggeration', '1.0')
    polys.set('minPolySize', '0.0')
    polys.set('polyDetail', '1')
    polys.set('showPolyBorders', '1')
    
    # Legend and additional UI
    legend = ET.SubElement(scheme, 'legend')
    legend.set('showSizeLegend', '1')
    legend.set('showColorLegend', '1')
    legend.set('showVehicleColorLegend', '0')
    
    tree = ET.ElementTree(root)
    tree.write(gui_file, encoding='utf-8', xml_declaration=True)
    print(f"Enhanced 3D GUI settings created: {gui_file}")
