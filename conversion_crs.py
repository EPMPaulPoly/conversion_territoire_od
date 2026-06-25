import json
from pyproj import Transformer

import os
import sys
from pyproj.datadir import set_data_dir

PROJ_PATH = r"C:\Users\paulc\miniconda3\envs\geospatial\Library\share\proj"
set_data_dir(PROJ_PATH)


# --- CONFIG ---
INPUT_FILE = "territoire_od_qc.json" 
OUTPUT_FILE = "output.geojson"

# Web Mercator -> WGS84
transformer = Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True)


def decode_ring(coords):
    """
    Decode Esri-style delta encoded ring.
    """
    x = coords[0]
    y = coords[1]

    decoded = [(x, y)]

    for i in range(2, len(coords), 2):
        x += coords[i]
        y += coords[i + 1]
        decoded.append((x, y))

    return decoded


def mercator_to_wgs84(coords):
    """
    Convert list of (x, y) in EPSG:3857 to lon/lat EPSG:4326.
    """
    return [transformer.transform(x, y) for x, y in coords]


def convert(input_data):
    features = []

    for feature in input_data["f"]:
        geom = feature["g"]
        props = feature["p"]

        if geom["t"] == "Polygon":
            rings = []

            for ring in geom["c"]:
                decoded = decode_ring(ring)
                wgs84 = mercator_to_wgs84(decoded)
                rings.append(wgs84)

            geojson_feature = {
                "type": "Feature",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": rings
                },
                "properties": {
                    input_data["attributeDefinitions"][0][0]: props[0]
                }
            }

            features.append(geojson_feature)

    return {
        "type": "FeatureCollection",
        "features": features
    }


# --- RUN ---
if __name__ == "__main__":
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    geojson = convert(data)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(geojson, f, ensure_ascii=False, indent=2)

    print("Conversion complete.")