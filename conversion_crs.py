"""
GeoJSON CRS Converter - Converts from Web Mercator (EPSG:3857) to other CRS
Handles compact GeoJSON format with delta Z coordinates
"""

import json
from typing import List, Tuple, Any
from pyproj import Transformer

# Load your JSON file
def load_json(filepath: str) -> dict:
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

# Convert a single point from source to target CRS
def convert_point(point: List[float], 
                  src_crs: str = "EPSG:3857", 
                  tgt_crs: str = "EPSG:4326") -> List[float]:
    """
    Convert [X, Y, Z...] from source to target CRS
    Preserves Z values (delta/elevation) during horizontal transformation
    """
    transformer = Transformer.from_crs(src_crs, tgt_crs, always_xy=True)
    
    # Only transform X and Y, keep Z intact
    x_new, y_new = transformer.transform(point[0], point[1])
    
    if len(point) > 2:
        # Keep remaining dimensions unchanged (Z deltas)
        return [x_new, y_new] + point[2:]
    else:
        return [x_new, y_new]

# Recursively convert all points in the FeatureCollection
def convert_features(data: dict, 
                     src_crs: str = "EPSG:3857", 
                     tgt_crs: str = "EPSG:4326") -> dict:
    """Convert all geometry coordinates in FeatureCollection"""
    
    converted = data.copy()
    
    for feature in converted.get('f', []):
        geom = feature.get('g', {})
        
        if geom.get('t') == 'Polygon':
            coords_list = geom.get('c', [])
            
            # Handle polygon rings (each ring has multiple points)
            new_coords = []
            for ring in coords_list:
                new_ring = []
                for point in ring:
                    # Each point should be [x, y, z, ...]
                    if isinstance(point, list):
                        new_ring.append(convert_point(point, src_crs, tgt_crs))
                    else:
                        new_ring.append(point)
                new_coords.append(new_ring)
            
            geom['c'] = new_coords
    
    return converted

# Main execution
if __name__ == "__main__":
    # Configuration
    INPUT_FILE = "../Données/territoire_od_qc.json"           # Replace with your filename
    OUTPUT_FILE = "./data/converted_output.json"   # Output filename
    
    # Source CRS (from your JSON proj string)
    SOURCE_CRS = "EPSG:3857"  # Web Mercator
    
    # Target CRS options (choose one):
    TARGET_CRS = "EPSG:4326"  # WGS84 (lat/lon) - MOST COMMON
    # TARGET_CRS = "EPSG:4258"  # ETRS89 (European reference)
    # TARGET_CRS = "EPSG:32630"  # UTM Zone 30N (for Western Europe)
    # TARGET_CRS = "EPSG:32631"  # UTM Zone 31N (for Central Europe)
    
    print(f"Converting from {SOURCE_CRS} to {TARGET_CRS}...")
    
    try:
        # Load and convert
        data = load_json(INPUT_FILE)
        converted_data = convert_features(data, SOURCE_CRS, TARGET_CRS)
        
        # Save result
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(converted_data, f, indent=2)
        
        print(f"✓ Conversion complete! Saved to {OUTPUT_FILE}")
        
        # Summary info
        original_points = sum(len(ring) for feat in data.get('f', []) 
                              for ring in feat.get('g', {}).get('c', [])[0])
        print(f"  Processed {original_points} coordinate points")
        print(f"  Z values preserved: {converted_data.get('attributeDefinitions', [])}")
        
    except FileNotFoundError:
        print(f"✗ Error: File '{INPUT_FILE}' not found")
    except Exception as e:
        print(f"✗ Error: {e}")