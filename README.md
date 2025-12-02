# Figma → HTML/CSS Converter

This project converts any Figma design into HTML + CSS using the Figma REST API.

## 🚀 How it works

1. Fetch Figma file via REST API  
2. Parse each node (FRAME, TEXT, RECTANGLE, COMPONENT)  
3. Convert layout → CSS  
4. Convert styles → CSS (colors, fonts, sizes, absolute positions)  
5. Output `index.html` and `styles.css`

## 📁 Output

output/index.html
output/styles.css

## 💾 Caching

The converter automatically caches Figma API responses to reduce API calls and improve performance:

- **Cache Location**: `cache/figma_{FILE_KEY}.json`
- **Automatic Usage**: If a cache file exists, it will be used by default instead of fetching from the API
- **Auto-Update**: When fetching from the API succeeds, the cache is automatically updated
- **Fallback**: If the API request fails but a valid cache exists, the cached data will be used as a fallback

**Important**: When testing a new Figma file (different `FILE_KEY`), make sure to remove the old cache file first, or the converter may use cached data from a previous file. To force a fresh fetch from the API, simply delete the cache file for your `FILE_KEY`.

## 🔧 Running the project

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Create a `.env` file in the project root with your Figma credentials:
```env
FIGMA_API_KEY=your_figma_api_key_here
FIGMA_FILE_KEY=your_figma_file_key_here
```

3. Run the converter:
```bash
python src/main.py
```

### Getting your Figma credentials:
- **FIGMA_API_KEY**: Get from [Figma Account Settings](https://www.figma.com/settings) → Personal Access Tokens
- **FIGMA_FILE_KEY**: Extract from your Figma file URL: `https://www.figma.com/file/{FILE_KEY}/...`

## 🧪 Testing with Different Figma Files

To test the converter with a different Figma file:

1. **Get the new file key**:
   - Open your Figma design file in the browser
   - Copy the `FILE_KEY` from the URL: `https://www.figma.com/file/{FILE_KEY}/Your-Design-Name`
   - Example: If URL is `https://www.figma.com/file/abc123xyz/MyDesign`, then `FILE_KEY=abc123xyz`

2. **Update the `.env` file**:
   ```env
   FIGMA_API_KEY=your_figma_api_key_here
   FIGMA_FILE_KEY=your_new_file_key_here
   ```

3. **Remove old cache (important!)**:
   ```bash
   # Windows PowerShell
   Remove-Item cache\figma_*.json
   
   # Or delete the specific old cache file
   Remove-Item cache\figma_OLD_FILE_KEY.json
   ```

4. **Run the converter**:
   ```bash
   python src/main.py
   ```

5. **Check the output**:
   - Open `output/index.html` in your browser
   - Compare with the original Figma design
   - Check `output/styles.css` for generated styles

**Note**: The cache file is named based on the `FILE_KEY`, so each different file will have its own cache. Make sure to remove old cache files when switching between files to avoid using stale data.


## ⚠ Known Limitations

- Complex AutoLayout (hug contents, fill container)
- Blend modes (overlay, soft-light, multiply)
- Masks / boolean vector ops
- Multi-layer drop shadows
- Responsive constraints incomplete

## 🛠 Future Improvements

- Fully support AutoLayout rules
- Vector → SVG extraction
- Gradients
- Border radius per-corner
- Responsive layout generation
