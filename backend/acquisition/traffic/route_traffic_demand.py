
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]

NETWORK_FILE = (
    PROJECT_ROOT / "backend" / "data" / "raw" / "real"
    / "roads" / "extracted" / "greater_noida.net.xml"
)

TRIPS_FILE = (
    PROJECT_ROOT / "backend" / "data" / "raw" / "synthetic"
    / "traffic" / "greater_noida_traffic.trips.xml"
)

OUTPUT_DIR = (
    PROJECT_ROOT / "backend" / "data" / "raw"
    / "synthetic" / "traffic"
)

ROUTES_FILE = OUTPUT_DIR / "greater_noida_traffic.rou.xml"
ERROR_FILE = OUTPUT_DIR / "routing_errors.log"


def main():

    print("\nGREATER NOIDA TRAFFIC ROUTING")
    print("--------------------------------")

    if not NETWORK_FILE.exists():
        raise FileNotFoundError(NETWORK_FILE)

    if not TRIPS_FILE.exists():
        raise FileNotFoundError(TRIPS_FILE)

    command = [
        "duarouter",
        "--net-file", str(NETWORK_FILE),
        "--route-files", str(TRIPS_FILE),
        "--output-file", str(ROUTES_FILE),
        "--ignore-errors",
        "--no-warnings",
        "--error-log", str(ERROR_FILE)
    ]

    print("Starting DUAROUTER...")
    print("Input trips:", TRIPS_FILE)
    print("Output routes:", ROUTES_FILE)

    result = subprocess.run(
        command,
        capture_output=True,
        text=True
    )

    print("\nDUAROUTER OUTPUT:")
    print(result.stdout)

    if result.stderr:
        print("\nDUAROUTER MESSAGES:")
        print(result.stderr[:4000])

    if result.returncode != 0:
        print("\nROUTING FAILED")
        print("Return code:", result.returncode)
        return

    if not ROUTES_FILE.exists():
        print("ERROR: Route file was not created.")
        return

    print("\nROUTING COMPLETED")
    print("Route file saved:", ROUTES_FILE)

    if ERROR_FILE.exists():
        print("Routing error log:", ERROR_FILE)


if __name__ == "__main__":
    main()
