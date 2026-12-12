import json
from pathlib import Path
from validate_data import validate_design

ROOT = Path(__file__).resolve().parent.parent


def percentage(value, total):
    if total == 0:
        return None
    return round(value / total * 100, 4)


def extract_metrics(data):

    validation = validate_design(data)

    failed = [
        r["check"] for r in validation
        if r["status"] == "FAIL"
    ]

    if failed:
        raise ValueError("Invalid data: " + ", ".join(failed))

    project = data["project"]
    area = data["area"]
    power = data["power"]
    physical = data["physical"]

    metrics = {
        "data_origin": data["data_origin"],
        "design": project["name"],
        "run_id": project["run_id"],
        "technology_nm": project["technology_nm"],
        "stage": project["stage"],
        "clock_period_ns": project["clock_period_ns"],
        "frequency_mhz": round(
            1000 / project["clock_period_ns"], 4
        ),
        "standard_cells": area["standard_cells"],
        "macros": area["macros"],
        "total_instances": (
            area["standard_cells"] + area["macros"]
        ),
        "buffers": area["buffers"],
        "inverters": area["inverters"],
        "standard_cell_area_um2": area[
            "standard_cell_area_um2"
        ],
        "macro_area_um2": area["macro_area_um2"],
        "total_area_um2": area["total_area_um2"],
        "macro_area_percent": percentage(
            area["macro_area_um2"],
            area["total_area_um2"]
        ),
        "buffer_inverter_percent": percentage(
            area["buffers"] + area["inverters"],
            area["standard_cells"]
        ),
        "placement_density_percent": area[
            "placement_density_percent"
        ]
    }

    for mode in ("setup", "hold"):

        timing = data["timing"][mode]

        metrics[mode + "_wns_ns"] = timing["wns_ns"]

        metrics[mode + "_wns_ps"] = round(
            timing["wns_ns"] * 1000, 4
        )

        metrics[mode + "_tns_ns"] = timing["tns_ns"]

        metrics[mode + "_violating_paths"] = timing[
            "violating_paths"
        ]

        metrics[mode + "_total_paths"] = timing[
            "total_paths"
        ]

        metrics[mode + "_violation_percent"] = percentage(
            timing["violating_paths"],
            timing["total_paths"]
        )

        metrics[mode + "_status"] = (
            "NO PATHS"
            if timing["total_paths"] == 0
            else "VIOLATED"
            if timing["violating_paths"] > 0
            else "MET"
        )

    for key in ("internal", "switching", "leakage"):

        metrics[key + "_power_mw"] = power[key + "_mw"]

        metrics[key + "_power_percent"] = percentage(
            power[key + "_mw"],
            power["total_mw"]
        )

    metrics["total_power_mw"] = power["total_mw"]

    metrics["clock_count"] = len(data["clocks"])

    metrics["clocks"] = []

    for clock in data["clocks"]:

        metrics["clocks"].append({
            "name": clock["name"],
            "period_ns": clock["period_ns"],
            "frequency_mhz": round(
                1000 / clock["period_ns"], 4
            ),
            "skew_ns": clock["skew_ns"],
            "skew_ps": round(clock["skew_ns"] * 1000, 4),
            "latency_ns": clock["latency_ns"],
            "skew_percent": percentage(
                clock["skew_ns"],
                clock["period_ns"]
            )
        })

    metrics["max_clock_skew_ps"] = max(
        c["skew_ps"] for c in metrics["clocks"]
    )

    metrics["max_clock_skew_percent"] = max(
        c["skew_percent"] for c in metrics["clocks"]
    )

    metrics.update(physical)
    metrics.update(data["verification"])

    return metrics


def main():

    output_dir = ROOT / "output" / "extracted"
    output_dir.mkdir(parents=True, exist_ok=True)

    files = sorted((ROOT / "sample_data").glob("*.json"))

    if not files:
        raise SystemExit("No input files found")

    print("===== METRIC EXTRACTION =====")

    for path in files:

        with path.open() as file:
            data = json.load(file)

        metrics = extract_metrics(data)

        destination = output_dir / (
            metrics["run_id"] + "_metrics.json"
        )

        with destination.open("x") as file:
            json.dump(
                metrics, file,
                indent=2, allow_nan=False
            )

        print()
        print("Design:", metrics["design"])
        print("Run:", metrics["run_id"])
        print("Metric Fields:", len(metrics))
        print("Frequency:", metrics["frequency_mhz"], "MHz")
        print("Instances:", metrics["total_instances"])
        print("Setup WNS:", metrics["setup_wns_ps"], "ps")
        print("Setup Status:", metrics["setup_status"])
        print("Hold Status:", metrics["hold_status"])
        print("Total Power:", metrics["total_power_mw"], "mW")
        print("Clock Count:", metrics["clock_count"])
        print("Extraction: PASS")

    print()
    print("Processed Designs:", len(files))
    print("METRIC EXTRACTION: PASS")


if __name__ == "__main__":
    main()
