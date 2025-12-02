from converter.layout_engine import layout_to_css

class CSSBuilder:

    def build(self, node, parent=None):
        rules = []

        selector = f".node-{node['id']}".replace(":", "\\:")
        styles = []
        
        # Store node ID and selector for later use in fixes
        node_id_str = str(node.get("id", ""))
        selector_unescaped = selector.replace("\\:", ":")

        # Layout styles (includes background, borders, etc. from layout_to_css)
        if "style" in node:
            styles.extend(layout_to_css(node["style"]))

        # Check if parent is a flex container
        parent_is_flex = False
        if parent:
            parent_style = parent.get("style", {})
            parent_layout = parent_style.get("layout")
            parent_is_flex = parent_layout in ["HORIZONTAL", "VERTICAL"]

        # If node is inside a flex container, remove absolute positioning
        if parent_is_flex and node.get("style", {}).get("position") == "absolute":
            # Remove absolute positioning styles
            styles = [s for s in styles if not (s.startswith("position:") or s.startswith("left:") or s.startswith("top:"))]
            # Node should be a flex item, not absolutely positioned

        # Container positioning - ensure containers with absolutely positioned children are relative
        if node["type"] == "container":
            node_style = node.get("style", {})
            node_name = node.get("name", "")
            
            # Center the main frame on the canvas (typically the first frame child of canvas)
            # Check if this is a frame that's a direct child of canvas (parent is canvas)
            is_main_frame = False
            if parent:
                parent_name = parent.get("name", "")
                # If parent is canvas, this is likely the main content frame (regardless of frame name)
                # This works for any frame that's a direct child of canvas
                if parent_name == "canvas":
                    is_main_frame = True
                # Also check if parent is root and this is the first frame (for cases where canvas is skipped)
                elif parent_name == "root" and len(parent.get("children", [])) > 0:
                    # Check if this is the first frame child
                    siblings = parent.get("children", [])
                    if siblings and siblings[0].get("id") == node.get("id"):
                        is_main_frame = True
            
            # If this is the main frame, center it horizontally and position at top
            if is_main_frame:
                frame_width = node_style.get("width")
                if frame_width:
                    # Remove absolute positioning for top/left, use relative positioning instead
                    # This allows the page to scroll and see all content
                    styles = [s for s in styles if not (s.startswith("left:") or s.startswith("top:") or s.startswith("position:"))]
                    styles.insert(0, "position: relative;")
                    # Center horizontally only, not vertically - use margin: 0 auto for horizontal centering
                    styles.append("margin: 0 auto;")
                    # Explicitly position at top to prevent vertical centering
                    styles.append("top: 0;")
                    # Remove any transform that might offset the frame
                    styles = [s for s in styles if not s.startswith("transform:")]
                    # Make the frame a positioning context for its children
                    # This ensures children are positioned relative to the frame, not the canvas
                    # Limit max-width to prevent the frame from being too wide on large screens
                    # This prevents visual duplication issues
                    if frame_width > 800:
                        styles.append(f"max-width: {frame_width}px;")
            
            # If this container is a flex container, children should not be absolutely positioned
            is_flex_container = node_style.get("layout") in ["HORIZONTAL", "VERTICAL"]
            
            # Check if container has borders but no background
            has_border = node_style.get("borderWidth") or any(s.startswith("border-") for s in styles)
            has_background = node_style.get("background") or node_style.get("backgroundColor") or any(s.startswith("background:") for s in styles)
            
            # Only add default white background if there's a border and no background is specified
            # This is for input fields that should have white backgrounds by default
            # Note: This is a reasonable default for form inputs, but ideally should come from Figma data
            # BUT: Don't add white background if the container already has a background from Figma fills
            if has_border and not has_background:
                # Check if there's a background color in the node style that wasn't converted yet
                bg_from_figma = node_style.get("backgroundColor")
                if bg_from_figma:
                    styles.append(f"background: {bg_from_figma};")
                else:
                    # Only add white background if there's no background from fills
                    # Check if background was set from fills (it would be in styles already)
                    has_fill_background = any("background:" in s for s in styles)
                    if not has_fill_background:
                        # Fallback: Add white background for containers with borders (like input fields)
                        # This assumes input fields typically have white backgrounds
                        styles.append("background: rgb(255, 255, 255);")
            
            # Fix white borders on white/transparent backgrounds - make them visible
            # This is common for input fields where borders should be visible
            if has_border:
                border_color_css = next((s for s in styles if s.startswith("border-color:")), None)
                if border_color_css:
                    border_color = border_color_css.replace("border-color:", "").replace(";", "").strip()
                    # Check if border is white
                    if border_color == "rgb(255, 255, 255)" or border_color == "rgba(255, 255, 255, 1)":
                        # Check background - get current background value from styles
                        bg_color = next((s for s in styles if s.startswith("background:")), None)
                        bg_val = bg_color.replace("background:", "").replace(";", "").strip() if bg_color else None
                        
                        # If element has a border and white/transparent background, fix the border
                        # Always fix white borders on elements with borders (likely input fields)
                        should_fix = True
                        if bg_val:
                            # Check if background is actually a dark color (then keep white border)
                            bg_lower = bg_val.lower().strip()
                            # Only keep white border if background is dark (not white/transparent)
                            if "rgb(255, 255, 255)" not in bg_val and "rgba(255, 255, 255" not in bg_val and bg_lower != "none" and bg_lower != "transparent" and bg_lower:
                                # Background is dark - white border is fine
                                should_fix = False
                        
                        if should_fix:
                            # Remove old border-color and add light gray one (standard input border color)
                            styles = [s for s in styles if not s.startswith("border-color:")]
                            styles.append("border-color: rgb(214, 214, 214);")
            
            # Check if container has children with absolute positioning (only if not a flex container)
            has_absolute_children = False
            if not is_flex_container:
                for child in node.get("children", []):
                    child_style = child.get("style", {})
                    if child_style.get("position") == "absolute":
                        has_absolute_children = True
                        break
            
            # If container has absolutely positioned children, make it relative
            # (unless it's already absolutely positioned itself or is a flex container)
            if has_absolute_children:
                node_position = node_style.get("position")
                if node_position != "absolute":
                    # Check if position is already in styles
                    has_position = any(s.startswith("position:") for s in styles)
                    if not has_position:
                        styles.insert(0, "position: relative;")
            
            # Root containers (document/canvas) should be relative if they have positioned children
            # Also ensure they don't cause unwanted centering
            if node.get("name") in ["root", "canvas"]:
                has_position = any(s.startswith("position:") for s in styles)
                if not has_position:
                    styles.insert(0, "position: relative;")
                # Ensure root containers start at the top and don't center content
                if "display:" not in " ".join(styles):
                    # Don't add display flex or any centering properties
                    pass
            
            # Handle connected input fields - remove borders between them
            # Check border-radius in the generated styles to determine if this is top or bottom field
            border_radius_css = next((s for s in styles if s.startswith("border-radius:")), None)
            if has_border and border_radius_css:
                # Extract border-radius value
                border_radius_value = border_radius_css.replace("border-radius:", "").replace(";", "").strip()
                
                # Parse border-radius values (format: "top-left top-right bottom-right bottom-left")
                # or single value
                radius_parts = border_radius_value.split()
                
                # Check if this is a top field (bottom corners are 0)
                # Pattern: "Xpx Xpx 0px 0px" (top-left, top-right, bottom-right, bottom-left)
                is_top_field = False
                is_bottom_field = False
                
                if len(radius_parts) == 4:
                    # Four-value syntax
                    bottom_right = radius_parts[2].replace("px", "").replace(".0", "")
                    bottom_left = radius_parts[3].replace("px", "").replace(".0", "")
                    top_left = radius_parts[0].replace("px", "").replace(".0", "")
                    top_right = radius_parts[1].replace("px", "").replace(".0", "")
                    
                    # Top field: bottom corners are 0
                    if (bottom_right == "0" or bottom_right == "0.0") and (bottom_left == "0" or bottom_left == "0.0"):
                        is_top_field = True
                    # Bottom field: top corners are 0
                    elif (top_left == "0" or top_left == "0.0") and (top_right == "0" or top_right == "0.0"):
                        is_bottom_field = True
                
                if is_top_field:
                    # This is top field - keep bottom border to show separator line
                    # Get border properties from styles or node_style (prefer Figma data)
                    border_width_val = node_style.get("borderWidth")
                    if border_width_val is not None:
                        border_width_css = f"border-width: {border_width_val}px;"
                    else:
                        border_width_css = next((s for s in styles if s.startswith("border-width:")), "border-width: 1px;")
                    
                    border_style_val = node_style.get("borderStyle", "solid")
                    border_style_css = next((s for s in styles if s.startswith("border-style:")), f"border-style: {border_style_val};")
                    
                    border_color_val = node_style.get("borderColor")
                    if border_color_val:
                        border_color_css = f"border-color: {border_color_val};"
                    else:
                        border_color_css = next((s for s in styles if s.startswith("border-color:")), None)
                        if not border_color_css:
                            # Fallback: if no border color found, use a light gray default
                            # This should rarely happen as borders from Figma should have colors
                            border_color_css = "border-color: rgb(214, 214, 214);"
                    
                    # Extract values
                    border_width_val = border_width_css.replace("border-width:", "").replace(";", "").strip()
                    border_style_val = border_style_css.replace("border-style:", "").replace(";", "").strip()
                    border_color_val = border_color_css.replace("border-color:", "").replace(";", "").strip()
                    
                    # Fix white border color if needed (for visibility on white backgrounds)
                    if border_color_val == "rgb(255, 255, 255)" or border_color_val == "rgba(255, 255, 255, 1)":
                        border_color_val = "rgb(214, 214, 214)"
                    
                    # Remove generic border properties
                    styles = [s for s in styles if not any(s.startswith(prefix) for prefix in ["border-width:", "border-style:", "border-color:", "border:"])]
                    # Add specific border sides - keep bottom border for separator
                    styles.append(f"border-top: {border_width_val} {border_style_val} {border_color_val};")
                    styles.append(f"border-left: {border_width_val} {border_style_val} {border_color_val};")
                    styles.append(f"border-right: {border_width_val} {border_style_val} {border_color_val};")
                    styles.append(f"border-bottom: {border_width_val} {border_style_val} {border_color_val};")
                
                elif is_bottom_field:
                    # This is bottom field - keep top border to show separator line
                    # Get border properties from styles or node_style (prefer Figma data)
                    border_width_val = node_style.get("borderWidth")
                    if border_width_val is not None:
                        border_width_css = f"border-width: {border_width_val}px;"
                    else:
                        border_width_css = next((s for s in styles if s.startswith("border-width:")), "border-width: 1px;")
                    
                    border_style_val = node_style.get("borderStyle", "solid")
                    border_style_css = next((s for s in styles if s.startswith("border-style:")), f"border-style: {border_style_val};")
                    
                    border_color_val = node_style.get("borderColor")
                    if border_color_val:
                        border_color_css = f"border-color: {border_color_val};"
                    else:
                        border_color_css = next((s for s in styles if s.startswith("border-color:")), None)
                        if not border_color_css:
                            # Fallback: if no border color found, use a light gray default
                            # This should rarely happen as borders from Figma should have colors
                            border_color_css = "border-color: rgb(214, 214, 214);"
                    
                    # Extract values
                    border_width_val = border_width_css.replace("border-width:", "").replace(";", "").strip()
                    border_style_val = border_style_css.replace("border-style:", "").replace(";", "").strip()
                    border_color_val = border_color_css.replace("border-color:", "").replace(";", "").strip()
                    
                    # Fix white border color if needed (for visibility on white backgrounds)
                    if border_color_val == "rgb(255, 255, 255)" or border_color_val == "rgba(255, 255, 255, 1)":
                        border_color_val = "rgb(214, 214, 214)"
                    
                    # Remove generic border properties
                    styles = [s for s in styles if not any(s.startswith(prefix) for prefix in ["border-width:", "border-style:", "border-color:", "border:"])]
                    # Add specific border sides - keep top border for separator
                    styles.append(f"border-top: {border_width_val} {border_style_val} {border_color_val};")
                    styles.append(f"border-left: {border_width_val} {border_style_val} {border_color_val};")
                    styles.append(f"border-right: {border_width_val} {border_style_val} {border_color_val};")
                    styles.append(f"border-bottom: {border_width_val} {border_style_val} {border_color_val};")

            # Final pass: Fix any remaining white borders on white/transparent backgrounds
            # This catches cases where the border wasn't fixed by the earlier logic
            border_color_css = next((s for s in styles if s.startswith("border-color:")), None)
            if border_color_css and has_border:
                border_color = border_color_css.replace("border-color:", "").replace(";", "").strip()
                if border_color == "rgb(255, 255, 255)" or border_color == "rgba(255, 255, 255, 1)":
                    # Check if background is white/transparent
                    bg_color = next((s for s in styles if s.startswith("background:")), None)
                    bg_val = bg_color.replace("background:", "").replace(";", "").strip() if bg_color else None
                    if not bg_val or "rgb(255, 255, 255)" in str(bg_val) or "rgba(255, 255, 255" in str(bg_val):
                        # Fix white border
                        styles = [s for s in styles if not s.startswith("border-color:")]
                        # Also fix any border-* properties that might have white color
                        styles = [s for s in styles if not (s.startswith("border-top:") or s.startswith("border-left:") or s.startswith("border-right:") or s.startswith("border-bottom:"))]
                        styles.append("border-color: rgb(214, 214, 214);")

        # Text styles - special handling for text inside flex containers
        if node["type"] == "text":
            style = node.get("style", {})
            if style.get("fontSize"):
                styles.append(f"font-size: {style['fontSize']}px;")
            if style.get("fontFamily"):
                font_family = style.get("fontFamily")
                # Add proper fallbacks for Inter font
                if font_family == "Inter":
                    styles.append(f"font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;")
                else:
                    styles.append(f"font-family: {font_family};")
            if style.get("fontWeight"):
                styles.append(f"font-weight: {style['fontWeight']};")
            if style.get("lineHeight"):
                styles.append(f"line-height: {style['lineHeight']}px;")
            
            # Ensure text color is visible - if white text on white background, adjust
            # First, remove any existing color from styles (from layout_to_css)
            styles = [s for s in styles if not s.startswith("color:")]
            
            text_color = style.get("color")
            
            if text_color:
                # Check if text is white and might be on a white background
                if text_color == "rgb(255, 255, 255)" or text_color == "rgba(255, 255, 255, 1)":
                    # Check parent background - if parent has white background, use dark color
                    if parent:
                        parent_style = parent.get("style", {})
                        parent_bg = parent_style.get("background") or parent_style.get("backgroundColor")
                        # Check if parent has white background
                        if parent_bg and ("rgb(255, 255, 255)" in str(parent_bg) or "rgba(255, 255, 255" in str(parent_bg)):
                            # White text on white background - use dark gray for visibility (placeholder text)
                            styles.append("color: rgb(128, 128, 128);")
                        else:
                            # White text is fine on colored background
                            styles.append(f"color: {text_color};")
                    else:
                        styles.append(f"color: {text_color};")
                else:
                    # Check if this is button text that should be white on colored background
                    # Generic check: if text is inside a container with a colored background (not white/transparent)
                    # and the text color matches the background, make it white for contrast
                    if parent:
                        parent_style = parent.get("style", {})
                        parent_bg = parent_style.get("background") or parent_style.get("backgroundColor")
                        # Check if parent has a colored background (not white/transparent)
                        if parent_bg and "rgb(255, 255, 255)" not in str(parent_bg) and "rgba(255, 255, 255" not in str(parent_bg):
                            # Check if text color is similar to background (likely needs contrast fix)
                            # For now, just use the text color as specified
                            styles.append(f"color: {text_color};")
                        else:
                            styles.append(f"color: {text_color};")
                    else:
                        styles.append(f"color: {text_color};")
            else:
                # No color specified - use default dark color
                styles.append("color: rgb(0, 0, 0);")
            
            # If text is inside a flex container, remove absolute positioning and fixed dimensions
            if parent_is_flex:
                # Remove absolute positioning, coordinates, and fixed dimensions
                # Text should be a flex item that flows naturally
                styles = [s for s in styles if not any(s.startswith(prefix) for prefix in [
                    "position:", "left:", "top:", "width:", "height:"
                ])]
                # Ensure text-align works properly (it's already set from Figma data)
                # The flex container's justify-content/align-items will handle positioning
            else:
                # For absolutely positioned text, check if it's centered
                text_align = style.get("textAlign", "left")
                if text_align == "center":
                    # For centered text, keep the width so text-align: center works properly
                    # Don't remove width for centered text
                    pass
                else:
                    # For non-centered text, remove width constraint to prevent text cutoff
                    text_content = node.get("characters", "")
                    if text_content:
                        # Remove width constraint - text should be able to display fully
                        styles = [s for s in styles if not s.startswith("width:")]

        # Final pass: Fix button backgrounds before generating CSS
        # Generic button detection: element with white background inside a container with colored background
        # This is a common pattern for buttons where the button background should match the parent
        is_potential_button = False
        
        if node["type"] == "container" or node["type"] == "rectangle":
            bg_color = next((s for s in styles if s.startswith("background:")), None)
            bg_val = bg_color.replace("background:", "").replace(";", "").strip() if bg_color else None
            has_white_bg = bg_val and ("rgb(255, 255, 255)" in bg_val or "rgba(255, 255, 255" in bg_val)
            
            # Check if this element has white background and is inside a container with colored background
            if has_white_bg and parent:
                parent_style = parent.get("style", {})
                parent_bg = parent_style.get("background") or parent_style.get("backgroundColor")
                # Check if parent has a colored background (not white/transparent)
                if parent_bg and "rgb(255, 255, 255)" not in str(parent_bg) and "rgba(255, 255, 255" not in str(parent_bg):
                    # Check if this element has text children or is a rectangle with text siblings
                    # This helps identify buttons vs other white elements
                    has_text_content = False
                    if node["type"] == "container":
                        # Check if container has text children
                        for child in node.get("children", []):
                            if child.get("type") == "text":
                                has_text_content = True
                                break
                    elif node["type"] == "rectangle" and parent:
                        # Check if rectangle has text siblings
                        for sibling in parent.get("children", []):
                            if sibling.get("type") == "text":
                                has_text_content = True
                                break
                    
                    # If it has text content, it might be a button
                    if has_text_content:
                        is_potential_button = True
        
        # Fix button background - use parent's background color if available
        if is_potential_button:
            bg_color = next((s for s in styles if s.startswith("background:")), None)
            bg_val = bg_color.replace("background:", "").replace(";", "").strip() if bg_color else None
            # If button has white background, try to get background from parent
            if bg_val and ("rgb(255, 255, 255)" in bg_val or "rgba(255, 255, 255" in bg_val):
                if parent:
                    parent_style = parent.get("style", {})
                    parent_bg = parent_style.get("background") or parent_style.get("backgroundColor")
                    if parent_bg and "rgb(255, 255, 255)" not in str(parent_bg) and "rgba(255, 255, 255" not in str(parent_bg):
                        styles = [s for s in styles if not s.startswith("background:")]
                        styles.append(f"background: {parent_bg};")
        
        # Final pass: Fix borders and backgrounds before generating CSS
        # This ensures all fixes are applied
        if node["type"] == "container" or node["type"] == "rectangle":
            border_color_css = next((s for s in styles if s.startswith("border-color:")), None)
            if border_color_css:
                border_color = border_color_css.replace("border-color:", "").replace(";", "").strip()
                # Fix gray borders on colored backgrounds (for icons) - should be white
                if border_color == "rgb(214, 214, 214)" or border_color == "rgba(214, 214, 214, 1)":
                    # Generic check: if element has gray border and is on a colored background (not white/transparent)
                    # it should have white border for visibility
                    has_colored_bg = False
                    
                    # Check if current node has no background (transparent, showing parent's background)
                    bg_color = next((s for s in styles if s.startswith("background:")), None)
                    bg_val = bg_color.replace("background:", "").replace(";", "").strip() if bg_color else None
                    
                    # Check parent background
                    if parent:
                        parent_style = parent.get("style", {})
                        parent_bg = parent_style.get("background") or parent_style.get("backgroundColor")
                        # Check if parent has a colored background (not white/transparent)
                        if parent_bg and "rgb(255, 255, 255)" not in str(parent_bg) and "rgba(255, 255, 255" not in str(parent_bg):
                            has_colored_bg = True
                    
                    # If no background on current element and parent has colored background
                    if not bg_val and has_colored_bg:
                        # Gray border on colored background - change to white for visibility
                        styles = [s for s in styles if not s.startswith("border-color:")]
                        # Also remove any border-* properties that might have the gray color
                        styles = [s for s in styles if not (s.startswith("border-top:") and "rgb(214, 214, 214)" in s)]
                        styles = [s for s in styles if not (s.startswith("border-left:") and "rgb(214, 214, 214)" in s)]
                        styles = [s for s in styles if not (s.startswith("border-right:") and "rgb(214, 214, 214)" in s)]
                        styles = [s for s in styles if not (s.startswith("border-bottom:") and "rgb(214, 214, 214)" in s)]
                        styles.append("border-color: rgb(255, 255, 255);")
                
                # Fix white borders on white/transparent backgrounds
                elif border_color == "rgb(255, 255, 255)" or border_color == "rgba(255, 255, 255, 1)":
                    bg_color = next((s for s in styles if s.startswith("background:")), None)
                    bg_val = bg_color.replace("background:", "").replace(";", "").strip() if bg_color else None
                    # If no background or white background, fix the border
                    if not bg_val or "rgb(255, 255, 255)" in str(bg_val) or "rgba(255, 255, 255" in str(bg_val):
                        # Remove white border-color
                        styles = [s for s in styles if not s.startswith("border-color:")]
                        # Add gray border
                        styles.append("border-color: rgb(214, 214, 214);")

        # Generate CSS rule
        if styles:
            rule = f"{selector} {{\n  " + "\n  ".join(styles) + "\n}\n\n"
            rules.append(rule)

        # Recurse for children
        for child in node.get("children", []):
            rules.append(self.build(child, parent=node))

        return "".join(rules)