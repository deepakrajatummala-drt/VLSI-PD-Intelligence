import json
from pathlib import Path

from extract_metrics import extract_metrics
from rule_loader import load_rules, rule_fingerprint

ROOT = Path(__file__).resolve().parent.parent


def screen_metric(
    finding_id, category, title, value,
    warning, critical, recommendations
):
    if value is None:
        severity = "INFO"
        status = "NOT VERIFIED"
        priority = None

    elif value >= critical:
        severity = "CRITICAL"
        status = "REVIEW"
        priority = "P0"

    elif value >= warning:
        severity = "HIGH"
        status = "REVIEW"
        priority = "P1"

    else:
        severity = "PASS"
        status = "WITHIN SCREENING LIMITS"
        priority = None

    return {
        "finding_id": finding_id,
        "category": category,
        "title": title,
        "status": status,
        "severity": severity,
        "priority": priority,
        "evidence": {
            "value_percent": value,
            "warning_percent": warning,
            "critical_percent": critical
        },
        "recommendations": (
            recommendations if severity != "PASS"
            else ["Continue monitoring this metric."]
        ),
        "root_cause_verified": False,
        "automatic_eco_authorized": False
    }


def analyze_area_power(metrics, rules):

    observations = [
        screen_metric(
            "AREA_DENSITY",
            "Placement",
            "Placement Density Screening",
            metrics["placement_density_percent"],
            rules["placement"]["density_warning_percent"],
            rules["placement"]["density_critical_percent"],
            [
                "Inspect local placement density.",
                "Review macro channels and pin accessibility.",
                "Evaluate placement blockages and core area.",
                "Check congestion and timing tradeoffs."
            ]
        ),
        screen_metric(
            "AREA_MACRO",
            "Area",
            "Macro Area Contribution",
            metrics["macro_area_percent"],
            rules["area"]["macro_warning_percent"],
            rules["area"]["macro_critical_percent"],
            [
                "Review macro placement and orientation.",
                "Inspect macro channel spacing.",
                "Evaluate floorplan feasibility."
            ]
        ),
        screen_metric(
            "AREA_BUFFER_INVERTER",
            "Area",
            "Buffer and Inverter Count Ratio",
            metrics["buffer_inverter_percent"],
            rules["area"]["buffer_inverter_warning_percent"],
            rules["area"]["buffer_inverter_critical_percent"],
            [
                "Review buffering and inverter distribution.",
                "Inspect high-fanout nets and transition limits.",
                "Separate clock and data-path buffering.",
                "Avoid removing cells without timing analysis."
            ]
        )
    ]

    power_components = {
        name: metrics[name + "_power_mw"]
        for name in ("internal", "switching", "leakage")
    }

    total_power = metrics["total_power_mw"]

    dominant = (
        max(power_components, key=power_components.get)
        if total_power > 0 else None
    )

    observations.append({
        "finding_id": "POWER_DISTRIBUTION",
        "category": "Power",
        "title": "Power Component Distribution",
        "status": "ANALYZED",
        "severity": "INFO",
        "priority": None,
        "evidence": {
            "total_power_mw": total_power,
            "components_mw": power_components,
            "dominant_component": dominant,
            "internal_percent": metrics["internal_power_percent"],
            "switching_percent": metrics["switching_power_percent"],
            "leakage_percent": metrics["leakage_power_percent"]
        },
        "recommendations": [
            "Verify switching activity assumptions.",
            "Inspect power by hierarchy and cell category.",
            "Review clock activity and gating opportunities.",
            "Compare power under equivalent conditions."
        ],
        "root_cause_verified": False,
        "automatic_eco_authorized": False
    })

    severity_counts = {
        level: sum(
            o["severity"] == level for o in observations
        )
        for level in ("CRITICAL", "HIGH", "INFO", "PASS")
    }

    return {
        "schema_version": "1.0",
        "report_type": "area_power_intelligence",
        "data_origin": "SYNTHETIC",
        "design": metrics["design"],
        "run_id": metrics["run_id"],
        "rule_sha256": rule_fingerprint(rules),
        "area_summary": {
            key: metrics[key]
            for key in (
                "total_area_um2",
                "standard_cell_area_um2",
                "macro_area_um2",
                "macro_area_percent",
                "buffer_inverter_percent",
                "placement_density_percent"
            )
        },
        "power_summary": {
            "total_power_mw": total_power,
            "components_mw": power_components,
            "dominant_component": dominant,
            "power_budget_verified": False
        },
        "total_observations": len(observations),
        "severity_counts": severity_counts,
        "observations": observations,
        "independent_signoff_verified": False,
        "tapeout_approval": False,
        "actual_llm_inference": False
    }


def main():

    rules = load_rules()

    output_dir = ROOT / "output" / "area_power"
    output_dir.mkdir(parents=True, exist_ok=True)

    files = sorted((ROOT / "sample_data").glob("*.json"))

    if not files:
        raise SystemExit("No input files found")

    print("===== AREA AND POWER INTELLIGENCE =====")

    for path in files:

        with path.open() as file:
            data = json.load(file)

        metrics = extract_metrics(data)
        report = analyze_area_power(metrics, rules)

        destination = output_dir / (
            report["run_id"] + "_area_power.json"
        )

        with destination.open("x") as file:
            json.dump(report, file, indent=2, allow_nan=False)

        print()
        print("Design:", report["design"])
        print("Run:", report["run_id"])
        print("Total Area:", metrics["total_area_um2"], "um2")
        print("Macro Area:", metrics["macro_area_percent"], "%")
        print("Buffer/Inverter Ratio:",
              metrics["buffer_inverter_percent"], "%")
        print("Placement Density:",
              metrics["placement_density_percent"], "%")
        print("Total Power:", metrics["total_power_mw"], "mW")
        print("Dominant Power Component:",
              report["power_summary"]["dominant_component"])

        for finding in report["observations"]:
            print(
                finding["severity"],
                "|", finding["title"],
                "|", finding["status"]
            )

        print("Severity Counts:", report["severity_counts"])
        print("Analysis: PASS")

    print()
    print("Processed Designs:", len(files))
    print("AREA AND POWER INTELLIGENCE: PASS")


if __name__ == "__main__":
    main()
