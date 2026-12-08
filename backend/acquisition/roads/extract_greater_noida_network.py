
import subprocess
from pathlib import Path

# Project paths

PROJECT_ROOT = Path(__file__).resolve().parents[3]

OSM_FILE = (
    PROJECT_ROOT
    / "backend"
    / "data"
    / "raw"
    / "real"
    / "roads"
    / "source"
    / "northern-zone.osm.pbf"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "backend"
    / "data"
    / "raw"
    / "real"
    / "roads"
    / "extracted"
)


OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "greater_noida.net.xml"

# Greater Noida study-area bounding box
# west, south, east, north
BOUNDING_BOX = "77.43,28.43,77.55,28.58"

def main():
    print("\nEXTRACTING GREATER NOIDA ROAD NETWORK")
    print("-------------------------------------")

    if not OSM_FILE.exists():
        raise FileNotFoundError(
            f"OSM source file not found: {OSM_FILE}"
        )

    command = [
        "netconvert",
        "--osm-files", str(OSM_FILE),
        "--keep-edges.in-geo-boundary", BOUNDING_BOX,
        "--output-file", str(OUTPUT_FILE),
        "--lefthand",
        "--roundabouts.guess",
        "--junctions.join",
        "--tls.guess",
        "--no-turnarounds",
    ]

    print("Input:", OSM_FILE)
    print("Output:", OUTPUT_FILE)
    print("Bounding box:", BOUNDING_BOX)
    print("\nStarting extraction. This may take several minutes...\n")

    result = subprocess.run(command, capture_output=True, text=True)

    if result.stdout:
        print(result.stdout)

    if result.returncode != 0:
        print("EXTRACTION FAILED")
        print(result.stderr)
        return

    if OUTPUT_FILE.exists():
        size_mb = OUTPUT_FILE.stat().st_size / (1024 * 1024)

        print("\nEXTRACTION SUCCESSFUL")
        print("Network file:", OUTPUT_FILE)
        print(f"File size: {size_mb:.2f} MB")
    else:
        print("Extraction finished, but output file was not found.")

if __name__ == "__main__":
    main()
