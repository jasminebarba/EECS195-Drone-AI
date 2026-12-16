"""Print a machine-readable summary of the synthetic run."""

import json

from telemetry import simulate

if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
