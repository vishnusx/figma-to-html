def layout_to_css(style):
    """Convert style dictionary to CSS rules."""
    css = []

    if not style:
        return css

    # Dimensions
    if "width" in style and style["width"] is not None:
        css.append(f"width: {style['width']}px;")

    if "height" in style and style["height"] is not None:
        css.append(f"height: {style['height']}px;")

    # Positioning
    if style.get("position") == "absolute":
        css.append("position: absolute;")
        if "x" in style:
            x_val = style['x']
            # Normalize very small values (scientific notation) to 0
            if abs(x_val) < 0.0001:
                css.append("left: 0px;")
            else:
                css.append(f"left: {x_val}px;")
        if "y" in style:
            y_val = style['y']
            # Normalize very small values to 0
            if abs(y_val) < 0.0001:
                css.append("top: 0px;")
            else:
                css.append(f"top: {y_val}px;")
    elif style.get("position") == "relative":
        css.append("position: relative;")

    # Layout (AutoLayout)
    if style.get("layout") == "HORIZONTAL":
        css.append("display: flex;")
        css.append("flex-direction: row;")
    elif style.get("layout") == "VERTICAL":
        css.append("display: flex;")
        css.append("flex-direction: column;")

    # Padding
    if "padding" in style:
        padding = style["padding"]
        if isinstance(padding, (int, float)):
            css.append(f"padding: {padding}px;")
        elif isinstance(padding, str):
            css.append(f"padding: {padding};")

    # Gap
    if "gap" in style:
        css.append(f"gap: {style['gap']}px;")

    # Border radius
    if "borderRadius" in style:
        radius = style["borderRadius"]
        if isinstance(radius, (int, float)):
            css.append(f"border-radius: {radius}px;")
        elif isinstance(radius, str):
            css.append(f"border-radius: {radius};")

    # Borders
    if "borderWidth" in style:
        css.append(f"border-width: {style['borderWidth']}px;")
    if "borderStyle" in style:
        css.append(f"border-style: {style['borderStyle']};")
    if "borderColor" in style:
        css.append(f"border-color: {style['borderColor']};")

    # Opacity
    if "opacity" in style:
        css.append(f"opacity: {style['opacity']};")

    # Box shadow
    if "boxShadow" in style:
        css.append(f"box-shadow: {style['boxShadow']};")

    # Filters
    if "filter" in style:
        css.append(f"filter: {style['filter']};")
    if "backdropFilter" in style:
        css.append(f"backdrop-filter: {style['backdropFilter']};")

    # Background
    if "background" in style:
        bg_val = style['background']
        # Don't output "None" as background - skip it (transparent)
        if bg_val is not None and str(bg_val).lower() != "none":
            css.append(f"background: {bg_val};")
    
    # Background color (backgroundColor property takes precedence if no background fill)
    if "backgroundColor" in style and "background" not in style:
        css.append(f"background: {style['backgroundColor']};")

    # Text color
    if "color" in style:
        css.append(f"color: {style['color']};")

    # Text alignment
    if "textAlign" in style:
        css.append(f"text-align: {style['textAlign']};")

    # Letter spacing
    if "letterSpacing" in style:
        css.append(f"letter-spacing: {style['letterSpacing']}px;")
    
    # Font family - ensure Inter has proper fallbacks
    if "fontFamily" in style:
        font_family = style["fontFamily"]
        if font_family == "Inter":
            css.append(f"font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;")
        else:
            css.append(f"font-family: {font_family};")

    # Overflow
    if "overflow" in style:
        css.append(f"overflow: {style['overflow']};")

    # Flexbox alignment
    if "justifyContent" in style:
        css.append(f"justify-content: {style['justifyContent']};")
    if "alignItems" in style:
        css.append(f"align-items: {style['alignItems']};")

    return css
