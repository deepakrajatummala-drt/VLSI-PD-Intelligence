import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "sample_data"

SCENARIOS = [
    ("run_a", 62, 0.045, 0.018, 0, 0, 120, 0),
    ("run_b", 74, -0.035, -0.012, 48, 15, 138, 3),
    ("run_c", 88, -0.180, -0.048, 720, 96, 167, 27),
]


def build_design(scenario):

    run_id, density, setup, hold, sv, hv, power, drc = scenario

    return {
        "schema_version": "1.0",
        "data_origin": "SYNTHETIC",
        "project": {
            "name": "DEMO_SOC",
            "run_id": run_id,
            "technology_nm": 28,
            "stage": "Post Route",
            "clock_period_ns": 1.0
        },
        "area": {
            "standard_cells": 82000,
            "macros": 24,
            "buffers": 4200,
            "inverters": 3100,
            "standard_cell_area_um2": 124000,
            "macro_area_um2": 76000,
            "total_area_um2": 200000,
            "placement_density_percent": density
        },
        "timing": {
            "setup": {
                "wns_ns": setup,
                "tns_ns": round(min(setup, 0) * sv * 0.4, 6),
                "violating_paths": sv,
                "total_paths": 18000
            },
            "hold": {
                "wns_ns": hold,
                "tns_ns": round(min(hold, 0) * hv * 0.4, 6),
                "violating_paths": hv,
                "total_paths": 18000
            }
        },
        "power": {
            "internal_mw": round(power * 0.55, 3),
            "switching_mw": round(power * 0.35, 3),
            "leakage_mw": round(power * 0.10, 3),
            "total_mw": power
        },
        "clocks": [
            {
                "name": "core_clk",
                "period_ns": 1.0,
                "skew_ns": round(density / 1000, 3),
                "latency_ns": 0.25
            },
            {
                "name": "bus_clk",
                "period_ns": 2.0,
                "skew_ns": 0.075,
                "latency_ns": 0.32
            }
        ],
        "physical": {
            "routing_overflow_percent": max(0, density - 75) * 0.2,
            "router_drc_violations": drc,
            "unplaced_instances": 0
        },
        "verification": {
            "independent_signoff_verified": False,
            "tapeout_approval": False,
            "actual_llm_inference": False
        }
    }


def main():

    DATA_DIR.mkdir(exist_ok=True)

    print("===== SYNTHETIC DATA GENERATION =====")

    for scenario in SCENARIOS:

        data = build_design(scenario)

        run_id = data["project"]["run_id"]
        destination = DATA_DIR / (run_id + ".json")

        with destination.open("x") as file:
            json.dump(data, file, indent=2, allow_nan=False)

        print("Generated:", destination.name)
        print("Density:", data["area"]["placement_density_percent"])
        print("Setup WNS:", data["timing"]["setup"]["wns_ns"])
        print("Data Origin:", data["data_origin"])
        print()

    print("Synthetic Designs Generated: 3")
    print("Proprietary Data Used: NONE")
    print("SYNTHETIC DATA GENERATION: PASS")


if __name__ == "__main__":
    main()
