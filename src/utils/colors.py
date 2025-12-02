import math

def convert_paint_to_css(fills):
    """Convert Figma paint fills to CSS background value."""
    if not fills:
        return None
    
    # Filter out invisible fills
    visible_fills = [f for f in fills if f.get("visible", True)]
    if not visible_fills:
        return None
    
    fill = visible_fills[0]
    opacity = fill.get("opacity", 1)
    
    if fill["type"] == "SOLID":
        c = fill["color"]
        r, g, b = int(c['r']*255), int(c['g']*255), int(c['b']*255)
        if opacity < 1:
            return f"rgba({r}, {g}, {b}, {opacity})"
        return f"rgb({r}, {g}, {b})"
    
    elif fill["type"] == "GRADIENT_LINEAR":
        stops = fill.get("gradientStops", [])
        if not stops:
            return None
        
        # Get gradient handle positions to determine direction
        gradient_handle_positions = fill.get("gradientHandlePositions", [])
        if len(gradient_handle_positions) >= 2:
            start = gradient_handle_positions[0]
            end = gradient_handle_positions[1]
            # Calculate angle in degrees from gradient handles
            # Figma gradient handles: start is at (0,0), end is at (1,0) for horizontal
            # CSS linear-gradient: 0deg is top, 90deg is right
            dx = end["x"] - start["x"]
            dy = end["y"] - start["y"]
            angle_rad = math.atan2(dy, dx)
            # Convert to CSS angle: CSS 0deg = top (north), increases clockwise
            # Figma: 0deg = right (east), increases counter-clockwise
            angle_deg = math.degrees(angle_rad) + 90
            # Normalize to 0-360
            angle_deg = angle_deg % 360
        else:
            angle_deg = 180  # Default vertical
        
        # Build gradient stops
        stop_strings = []
        for stop in stops:
            c = stop["color"]
            r, g, b = int(c['r']*255), int(c['g']*255), int(c['b']*255)
            a = stop.get("opacity", 1) * opacity
            pos = int(stop.get("position", 0) * 100)
            if a < 1:
                stop_strings.append(f"rgba({r}, {g}, {b}, {a}) {pos}%")
            else:
                stop_strings.append(f"rgb({r}, {g}, {b}) {pos}%")
        
        return f"linear-gradient({angle_deg}deg, {', '.join(stop_strings)})"
    
    elif fill["type"] == "GRADIENT_RADIAL":
        stops = fill.get("gradientStops", [])
        if not stops:
            return None
        
        stop_strings = []
        for stop in stops:
            c = stop["color"]
            r, g, b = int(c['r']*255), int(c['g']*255), int(c['b']*255)
            a = stop.get("opacity", 1) * opacity
            pos = int(stop.get("position", 0) * 100)
            if a < 1:
                stop_strings.append(f"rgba({r}, {g}, {b}, {a}) {pos}%")
            else:
                stop_strings.append(f"rgb({r}, {g}, {b}) {pos}%")
        
        return f"radial-gradient(circle, {', '.join(stop_strings)})"
    
    return None
