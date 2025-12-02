from utils.colors import convert_paint_to_css
from utils.transforms import extract_transform
from utils.logger import log

class NodeParser:

    def parse_node(self, node, parent_abs_x=0, parent_abs_y=0):
        node_type = node.get("type")

        # Handle the root Document node
        if node_type == "DOCUMENT":
            # Only parse the first CANVAS child (main page)
            # This prevents duplicate rendering when there are multiple pages/canvases
            children = []
            document_children = node.get("children", [])
            
            # Find the first CANVAS child (main page)
            main_canvas = None
            for c in document_children:
                if c.get("type") == "CANVAS":
                    main_canvas = c
                    break
            
            # If we found a main canvas, parse only that one
            if main_canvas:
                parsed = self.parse_node(main_canvas)
                if parsed:
                    children.append(parsed)
            else:
                # Fallback: parse all children if no CANVAS found
                for c in document_children:
                    parsed = self.parse_node(c)
                    if parsed:
                        children.append(parsed)
            
            return {
                "type": "container",
                "id": node.get("id", "document-root"),
                "name": "root",
                "children": children,
                "style": {}
            }
        if node_type == "CANVAS":
            # Only parse the first FRAME child of canvas (main content frame)
            # This prevents duplicate rendering when there are multiple frames/pages
            children = []
            canvas_children = node.get("children", [])
            
            # Find the first FRAME child (main content frame)
            main_frame = None
            for c in canvas_children:
                if c.get("type") == "FRAME":
                    main_frame = c
                    break
            
            # If we found a main frame, parse only that one
            if main_frame:
                parsed = self.parse_node(main_frame)
                if parsed:
                    children.append(parsed)
            else:
                # Fallback: parse all children if no FRAME found
                for c in canvas_children:
                    parsed = self.parse_node(c)
                    if parsed:
                        children.append(parsed)
            
            # Extract canvas background color
            style = {}
            bg_color = node.get("backgroundColor")
            if bg_color:
                r, g, b = int(bg_color.get('r', 0)*255), int(bg_color.get('g', 0)*255), int(bg_color.get('b', 0)*255)
                a = bg_color.get('a', 1)
                if a < 1:
                    style["background"] = f"rgba({r}, {g}, {b}, {a})"
                else:
                    style["background"] = f"rgb({r}, {g}, {b})"
            
            return {
                "type": "container",
                "id": node.get("id", "canvas-root"),
                "name": "canvas",
                "children": children,
                "style": style
            }

        if node_type in ["FRAME", "GROUP", "COMPONENT", "INSTANCE"]:
            return self._parse_container(node, parent_abs_x, parent_abs_y)
        
        # Handle other shape types as rectangles
        if node_type in ["ELLIPSE", "VECTOR", "STAR", "POLYGON", "LINE"]:
            return self._parse_rectangle(node, parent_abs_x, parent_abs_y)

        if node_type == "RECTANGLE":
            return self._parse_rectangle(node, parent_abs_x, parent_abs_y)

        if node_type == "TEXT":
            return self._parse_text(node, parent_abs_x, parent_abs_y)

        log(f"Skipping unsupported node type: {node_type}")
        return None

    def _parse_container(self, node, parent_abs_x=0, parent_abs_y=0):
        style = extract_transform(node)
        
        # Convert absolute coordinates to relative coordinates (relative to parent)
        if "x" in style:
            style["x"] = style["x"] - parent_abs_x
        if "y" in style:
            style["y"] = style["y"] - parent_abs_y
        
        # Extract background fills for containers
        fills = node.get("fills", [])
        if fills:
            bg = convert_paint_to_css(fills)
            if bg:
                style["background"] = bg
        
        # Store this node's absolute position for its children
        node_box = node.get("absoluteBoundingBox", {})
        node_abs_x = node_box.get("x", 0)
        node_abs_y = node_box.get("y", 0)
        
        # Parse children - they will be positioned relative to this container
        children = []
        for c in node.get("children", []):
            child = self.parse_node(c, parent_abs_x=node_abs_x, parent_abs_y=node_abs_y)
            if child:
                children.append(child)
        
        return {
            "type": "container",
            "id": node["id"],
            "name": node.get("name", ""),
            "children": children,
            "style": style
        }

    def _parse_rectangle(self, node, parent_abs_x=0, parent_abs_y=0):
        style = extract_transform(node)
        
        # Convert absolute coordinates to relative coordinates (relative to parent)
        if "x" in style:
            style["x"] = style["x"] - parent_abs_x
        if "y" in style:
            style["y"] = style["y"] - parent_abs_y
        
        fills = node.get("fills", [])
        return {
            "type": "rectangle",
            "id": node["id"],
            "style": {
                **style,
                "background": convert_paint_to_css(fills)
            }
        }

    def _parse_text(self, node, parent_abs_x=0, parent_abs_y=0):
        style_obj = node.get("style", {})
        style = extract_transform(node)
        
        # Convert absolute coordinates to relative coordinates (relative to parent)
        if "x" in style:
            style["x"] = style["x"] - parent_abs_x
        if "y" in style:
            style["y"] = style["y"] - parent_abs_y
        
        # Font properties
        style["fontSize"] = style_obj.get("fontSize")
        style["fontFamily"] = style_obj.get("fontFamily")
        style["lineHeight"] = style_obj.get("lineHeightPx")
        style["fontWeight"] = style_obj.get("fontWeight")
        
        # Text color from fills
        fills = node.get("fills", [])
        if fills:
            text_color = convert_paint_to_css(fills)
            if text_color:
                style["color"] = text_color
        # If no color is set and text is inside a white container, use a default dark color
        # This handles cases where text might be invisible (white on white)
        if "color" not in style:
            # Default to black/dark gray if no color is specified
            style["color"] = "rgb(0, 0, 0)"
        
        # Text alignment
        text_align = style_obj.get("textAlignHorizontal", "LEFT")
        if text_align == "CENTER":
            style["textAlign"] = "center"
        elif text_align == "RIGHT":
            style["textAlign"] = "right"
        elif text_align == "JUSTIFIED":
            style["textAlign"] = "justify"
        else:
            style["textAlign"] = "left"
        
        # Letter spacing
        letter_spacing = style_obj.get("letterSpacing")
        if letter_spacing:
            if isinstance(letter_spacing, dict) and letter_spacing.get("unit") == "PIXELS":
                style["letterSpacing"] = letter_spacing.get("value", 0)
            elif isinstance(letter_spacing, (int, float)):
                style["letterSpacing"] = letter_spacing
        
        return {
            "type": "text",
            "id": node["id"],
            "characters": node.get("characters", ""),
            "style": style
        }
