import os
import json
from dotenv import load_dotenv, dotenv_values
import requests

from api.figma_client import FigmaClient
from parser.node_parser import NodeParser
from converter.html_builder import HTMLBuilder
from converter.css_builder import CSSBuilder

# Load environment variables from .env
# Look for .env file in the project root (one level up from src/)
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
env_path = os.path.join(project_root, ".env")

# Read .env file directly to ensure we get the exact values from the file
# This bypasses any system environment variables that might have been set via setx
API_KEY = None
FILE_KEY = None

if os.path.exists(env_path):
    # Read .env file line by line to parse it manually
    # This ensures we get the exact values from the file, not from environment
    with open(env_path, 'r', encoding='utf-8-sig') as f:  # utf-8-sig automatically handles BOM
        for line in f:
            line = line.strip()
            # Skip empty lines and comments
            if not line or line.startswith('#'):
                continue
            # Parse KEY=VALUE format
            if '=' in line:
                key, value = line.split('=', 1)
                key = key.strip()
                value = value.strip()
                # Remove quotes if present
                if value.startswith('"') and value.endswith('"'):
                    value = value[1:-1]
                elif value.startswith("'") and value.endswith("'"):
                    value = value[1:-1]
                
                if key == "FIGMA_API_KEY":
                    API_KEY = value
                elif key == "FIGMA_FILE_KEY":
                    FILE_KEY = value
    
    # Explicitly set environment variables from .env file
    # This ensures they override any system environment variables
    if API_KEY:
        os.environ["FIGMA_API_KEY"] = API_KEY
    if FILE_KEY:
        os.environ["FIGMA_FILE_KEY"] = FILE_KEY

# Fallback to load_dotenv if .env file reading didn't work
# This handles cases where .env file might be in a different location
if not API_KEY or not FILE_KEY:
    load_dotenv(env_path, override=True)
    load_dotenv(override=True)  # Also try current directory
    
    if not API_KEY:
        API_KEY = os.getenv("FIGMA_API_KEY")
    if not FILE_KEY:
        FILE_KEY = os.getenv("FIGMA_FILE_KEY")

OUTPUT_HTML = "output/index.html"
OUTPUT_CSS = "output/styles.css"
CACHE_DIR = "cache"
CACHE_FILE = os.path.join(CACHE_DIR, f"figma_{FILE_KEY}.json")

def main():
    if not API_KEY:
        raise Exception("❌ FIGMA_API_KEY is missing. Make sure it is in your .env file.")
    
    if not FILE_KEY:
        raise Exception("❌ FIGMA_FILE_KEY is missing. Make sure it is in your .env file.")

    # 1. Fetch file from Figma API (with caching)
    data = None
    cached_data = None
    
    # Check if cached data exists and load it
    if os.path.exists(CACHE_FILE):
        print(f"[FigmaToHTML] Reading cached data from {CACHE_FILE}...")
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                cached_data = json.load(f)
            print("[FigmaToHTML] Cached data loaded successfully.")
            data = cached_data  # Use cached data by default
        except (json.JSONDecodeError, IOError) as e:
            print(f"[FigmaToHTML] Error reading cache file: {e}. Will try to fetch from API...")
            cached_data = None
    
    # Try to fetch from API if cache doesn't exist
    if cached_data is None:
        print("[FigmaToHTML] Fetching Figma file from API...")
        try:
            client = FigmaClient(API_KEY, FILE_KEY)
            data = client.get_file()
            
            # Save to cache
            os.makedirs(CACHE_DIR, exist_ok=True)
            try:
                with open(CACHE_FILE, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                print(f"[FigmaToHTML] Data cached to {CACHE_FILE}")
            except IOError as e:
                print(f"[FigmaToHTML] Warning: Could not save cache file: {e}")
            
            print("[FigmaToHTML] Figma file fetched successfully.")
        except requests.exceptions.HTTPError as e:
            error_msg = str(e)
            status_code = e.response.status_code if hasattr(e, 'response') and e.response else None
            
            if status_code == 403:
                print(f"[FigmaToHTML] ❌ 403 Forbidden: Access denied to this Figma file.")
                print(f"[FigmaToHTML] Possible reasons:")
                print(f"  - Invalid API key")
                print(f"  - File is private and API key doesn't have access")
                print(f"  - File key is incorrect")
            elif status_code == 404:
                print(f"[FigmaToHTML] ❌ 404 Not Found: Figma file not found.")
                print(f"[FigmaToHTML] Check if the FILE_KEY is correct.")
            elif status_code == 429:
                print(f"[FigmaToHTML] ❌ 429 Too Many Requests: Rate limit exceeded.")
                print(f"[FigmaToHTML] Please wait before trying again.")
            else:
                print(f"[FigmaToHTML] ❌ HTTP Error {status_code}: {error_msg}")
            
            # If we have cached data, use it as fallback
            if cached_data is not None:
                print(f"[FigmaToHTML] ⚠ Using cached data as fallback...")
                data = cached_data
            else:
                raise Exception(f"❌ Could not fetch Figma file and no valid cache available. Error: {error_msg}")
        except Exception as e:
            error_msg = str(e)
            print(f"[FigmaToHTML] ❌ Error fetching from API: {error_msg}")
            
            # If we have cached data, use it as fallback
            if cached_data is not None:
                print(f"[FigmaToHTML] ⚠ Using cached data as fallback...")
                data = cached_data
            else:
                raise Exception(f"❌ Could not fetch Figma file and no valid cache available. Error: {error_msg}")

    root_node = data["document"]

    # 2. Parse Figma JSON
    parser = NodeParser()
    parsed_tree = parser.parse_node(root_node)

    if not parsed_tree:
        raise Exception("❌ Could not parse root node. Check parser logic.")

    # 3. Build HTML + CSS
    html_builder = HTMLBuilder()
    css_builder = CSSBuilder()

    html_body = html_builder.build(parsed_tree)
    css_output = css_builder.build(parsed_tree)

    # 4. Extract canvas background color from parsed tree
    canvas_bg_color = "#ffffff"  # Default to white
    def find_canvas(node):
        if node.get("name") == "canvas":
            bg = node.get("style", {}).get("background")
            if bg:
                return bg
        for child in node.get("children", []):
            result = find_canvas(child)
            if result:
                return result
        return None
    
    canvas_bg = find_canvas(parsed_tree)
    if canvas_bg:
        # Convert rgb() or rgba() to hex or keep as is
        if canvas_bg.startswith("rgb"):
            canvas_bg_color = canvas_bg
        else:
            canvas_bg_color = canvas_bg

    # 5. Add base CSS styles (generic, no hardcoded node IDs)
    base_css = f"""/* Base styles */
* {{
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}}

html, body {{
  width: 100%;
  min-height: 100%;
  margin: 0;
  padding: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  background-color: {canvas_bg_color};
  overflow-y: auto;
  overflow-x: auto;
}}

body {{
  position: relative;
  padding: 0;
}}

"""
    
    css_final = base_css + css_output

    # 6. Wrap HTML inside a proper document structure
    html_final = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Figma Output</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="styles.css">
</head>
<body>
{html_body}
</body>
</html>
"""

    # 7. Write files
    os.makedirs("output", exist_ok=True)

    with open(OUTPUT_HTML, "w", encoding="utf-8") as f:
        f.write(html_final)

    with open(OUTPUT_CSS, "w", encoding="utf-8") as f:
        f.write(css_final)

    print("HTML/CSS files generated in /output")


if __name__ == "__main__":
    main()
