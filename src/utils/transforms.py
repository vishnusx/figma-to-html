def extract_transform(node):
    """Extract layout and styling properties from a Figma node."""
    box = node.get("absoluteBoundingBox", {})
    
    style = {
        "x": box.get("x", 0),
        "y": box.get("y", 0),
        "width": box.get("width"),
        "height": box.get("height"),
        "position": "absolute"
    }
    
    # Corner radius
    corner_radius = node.get("cornerRadius")
    if corner_radius is not None:
        style["borderRadius"] = corner_radius
    
    # Per-corner radius (overrides cornerRadius if present)
    rectangle_corner_radii = node.get("rectangleCornerRadii")
    if rectangle_corner_radii and len(rectangle_corner_radii) == 4:
        top_left, top_right, bottom_right, bottom_left = rectangle_corner_radii
        if top_left == top_right == bottom_right == bottom_left:
            style["borderRadius"] = top_left
        else:
            style["borderRadius"] = f"{top_left}px {top_right}px {bottom_right}px {bottom_left}px"
    
    # Opacity
    opacity = node.get("opacity")
    if opacity is not None and opacity < 1:
        style["opacity"] = opacity
    
    # Strokes (borders)
    strokes = node.get("strokes", [])
    if strokes:
        visible_strokes = [s for s in strokes if s.get("visible", True)]
        if visible_strokes:
            stroke = visible_strokes[0]
            if stroke["type"] == "SOLID":
                c = stroke["color"]
                r, g, b = int(c['r']*255), int(c['g']*255), int(c['b']*255)
                stroke_opacity = stroke.get("opacity", 1)
                
                stroke_weight = node.get("strokeWeight", 1)
                stroke_align = node.get("strokeAlign", "INSIDE")
                
                if stroke_opacity < 1:
                    color = f"rgba({r}, {g}, {b}, {stroke_opacity})"
                else:
                    color = f"rgb({r}, {g}, {b})"
                
                style["borderColor"] = color
                style["borderWidth"] = stroke_weight
                style["borderStyle"] = "solid"
                
                # Handle stroke alignment (INSIDE, OUTSIDE, CENTER)
                if stroke_align == "OUTSIDE":
                    # For outside strokes, we need to adjust the box
                    style["borderWidth"] = stroke_weight
                elif stroke_align == "CENTER":
                    style["borderWidth"] = stroke_weight
    
    # Effects (shadows, blurs)
    effects = node.get("effects", [])
    if effects:
        visible_effects = [e for e in effects if e.get("visible", True)]
        shadow_strings = []
        for effect in visible_effects:
            if effect["type"] == "DROP_SHADOW":
                color = effect.get("color", {})
                r, g, b = int(color.get('r', 0)*255), int(color.get('g', 0)*255), int(color.get('b', 0)*255)
                a = effect.get("opacity", 1)
                x = effect.get("offset", {}).get("x", 0)
                y = effect.get("offset", {}).get("y", 0)
                radius = effect.get("radius", 0)
                spread = effect.get("spread", 0)
                
                if a < 1:
                    shadow_color = f"rgba({r}, {g}, {b}, {a})"
                else:
                    shadow_color = f"rgb({r}, {g}, {b})"
                
                shadow_strings.append(f"{x}px {y}px {radius}px {spread}px {shadow_color}")
            elif effect["type"] == "INNER_SHADOW":
                color = effect.get("color", {})
                r, g, b = int(color.get('r', 0)*255), int(color.get('g', 0)*255), int(color.get('b', 0)*255)
                a = effect.get("opacity", 1)
                x = effect.get("offset", {}).get("x", 0)
                y = effect.get("offset", {}).get("y", 0)
                radius = effect.get("radius", 0)
                spread = effect.get("spread", 0)
                
                if a < 1:
                    shadow_color = f"rgba({r}, {g}, {b}, {a})"
                else:
                    shadow_color = f"rgb({r}, {g}, {b})"
                
                shadow_strings.append(f"inset {x}px {y}px {radius}px {spread}px {shadow_color}")
            elif effect["type"] == "LAYER_BLUR":
                radius = effect.get("radius", 0)
                style["filter"] = f"blur({radius}px)"
            elif effect["type"] == "BACKGROUND_BLUR":
                radius = effect.get("radius", 0)
                # Background blur is trickier, we'll use backdrop-filter
                style["backdropFilter"] = f"blur({radius}px)"
        
        if shadow_strings:
            style["boxShadow"] = ", ".join(shadow_strings)
    
    # Background color (backgroundColor property)
    bg_color = node.get("backgroundColor")
    if bg_color:
        r, g, b = bg_color.get('r', 0), bg_color.get('g', 0), bg_color.get('b', 0)
        a = bg_color.get('a', 1)
        # Only set background if alpha > 0 (transparent backgrounds should not override defaults)
        if a > 0:
            r_int, g_int, b_int = int(r*255), int(g*255), int(b*255)
            if a < 1:
                style["backgroundColor"] = f"rgba({r_int}, {g_int}, {b_int}, {a})"
            else:
                style["backgroundColor"] = f"rgb({r_int}, {g_int}, {b_int})"
    
    # Clipping
    clips_content = node.get("clipsContent", False)
    if clips_content:
        style["overflow"] = "hidden"
    
    # Layout properties (for AutoLayout frames)
    layout_mode = node.get("layoutMode")
    if layout_mode:
        style["layout"] = layout_mode
        style["layoutGrow"] = node.get("layoutGrow", 0)
        style["layoutAlign"] = node.get("layoutAlign", "MIN")
        
        # Padding
        padding_left = node.get("paddingLeft", 0)
        padding_right = node.get("paddingRight", 0)
        padding_top = node.get("paddingTop", 0)
        padding_bottom = node.get("paddingBottom", 0)
        
        if padding_left == padding_right == padding_top == padding_bottom:
            if padding_left > 0:
                style["padding"] = padding_left
        else:
            style["padding"] = f"{padding_top}px {padding_right}px {padding_bottom}px {padding_left}px"
        
        # Gap
        item_spacing = node.get("itemSpacing", 0)
        if item_spacing > 0:
            style["gap"] = item_spacing
        
        # Alignment
        primary_axis_align_items = node.get("primaryAxisAlignItems", "MIN")
        counter_axis_align_items = node.get("counterAxisAlignItems", "MIN")
        
        if layout_mode == "HORIZONTAL":
            if primary_axis_align_items == "CENTER":
                style["justifyContent"] = "center"
            elif primary_axis_align_items == "MAX":
                style["justifyContent"] = "flex-end"
            elif primary_axis_align_items == "SPACE_BETWEEN":
                style["justifyContent"] = "space-between"
            else:
                style["justifyContent"] = "flex-start"
            
            if counter_axis_align_items == "CENTER":
                style["alignItems"] = "center"
            elif counter_axis_align_items == "MAX":
                style["alignItems"] = "flex-end"
            else:
                style["alignItems"] = "flex-start"
        elif layout_mode == "VERTICAL":
            if primary_axis_align_items == "CENTER":
                style["alignItems"] = "center"
            elif primary_axis_align_items == "MAX":
                style["alignItems"] = "flex-end"
            elif primary_axis_align_items == "SPACE_BETWEEN":
                style["alignItems"] = "stretch"
            else:
                style["alignItems"] = "flex-start"
            
            if counter_axis_align_items == "CENTER":
                style["justifyContent"] = "center"
            elif counter_axis_align_items == "MAX":
                style["justifyContent"] = "flex-end"
            else:
                style["justifyContent"] = "flex-start"
    
    return style
