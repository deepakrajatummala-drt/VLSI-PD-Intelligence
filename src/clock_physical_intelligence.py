import json
from pathlib import Path

from extract_metrics import extract_metrics
from rule_loader import load_rules, rule_fingerprint

ROOT = Path(__file__).resolve().parent.parent


def screen(
    finding_id, category, title, value,
    warning, critical, unit, recommendations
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
        "severity": severity,
        "status": status,
        "priority": priority,
        "evidence": {
            "value": value,
            "unit": unit,
            "warning_threshold": warning,
            "critical_threshold": critical
        },
        "recommendations": (
            recommendations if severity != "PASS"
            else ["Preserve and monitor this metric."]
        ),
        "root_cause_verified": False,
        "automatic_eco_authorized": False
    }


def analyze_clock_physical(metrics, rules):

    observations = []

    for index, clock in enumerate(metrics["clocks"], 1):

        finding = screen(
            "CLOCK_SKEW_" + str(index),
            "Clock",
            "Clock Skew Screening: " + clock["name"],
            clock["skew_percent"],
            rules["clock"]["skew_warning_percent"],
            rules["clock"]["skew_critical_percent"],
            "%",
            [
                "Inspect launch and capture clock latency.",
                "Review clock tree topology and sink distribution.",
                "Evaluate clock routing and buffer placement.",
                "Check setup and hold timing tradeoffs."
            ]
        )

        finding["evidence"].update({
            "clock_name": clock["name"],
            "period_ns": clock["period_ns"],
            "frequency_mhz": clock["frequency_mhz"],
            "skew_ps": clock["skew_ps"],
            "latency_ns": clock["latency_ns"]
        })

        observations.append(finding)

    observations.append(screen(
        "PHYSICAL_CONGESTION",
        "Routing",
        "Routing Overflow Screening",
        metrics["routing_overflow_percent"],
        rules["routing"]["overflow_warning_percent"],
        rules["routing"]["overflow_critical_percent"],
        "%",
        [
            "Inspect local routing congestion hotspots.",
            "Review macro channels and pin accessibility.",
            "Evaluate placement density and routing resources.",
            "Recheck timing after congestion optimization."
        ]
    ))

    drc = screen(
        "PHYSICAL_DRC",
        "DRC",
        "Router DRC Screening",
        metrics["router_drc_violations"],
        rules["drc"]["warning_count"],
        rules["drc"]["critical_count"],
        "violations",
        [
            "Inspect violation types and affected layers.",
            "Review routing geometry around violations.",
            "Evaluate targeted routing corrections.",
            "Perform independent physical verification."
        ]
    )

    drc["evidence"]["independent_signoff_verified"] = False

    observations.append(drc)

    observations.append(screen(
        "PHYSICAL_UNPLACED",
        "Placement",
        "Unplaced Instance Screening",
        metrics["unplaced_instances"],
        1,
        1,
        "instances",
        [
            "Identify all unplaced instances.",
            "Review placement constraints and available sites.",
            "Verify placement legality after correction."
        ]
    ))

    severity_counts = {
        level: sum(
            o["severity"] == level for o in observations
        )
        for level in ("CRITICAL", "HIGH", "INFO", "PASS")
    }

    return {
        "schema_version": "1.0",
        "report_type": "clock_physical_intelligence",
        "data_origin": "SYNTHETIC",
        "design": metrics["design"],
        "run_id": metrics["run_id"],
        "rule_sha256": rule_fingerprint(rules),
        "clock_summary": {
            "clock_count": metrics["clock_count"],
            "clocks": metrics["clocks"],
            "max_clock_skew_ps": metrics["max_clock_skew_ps"],
            "max_clock_skew_percent": metrics[
                "max_clock_skew_percent"
            ]
        },
        "physical_summary": {
            "routing_overflow_percent": metrics[
                "routing_overflow_percent"
            ],
            "router_drc_violations": metrics[
                "router_drc_violations"
            ],
            "unplaced_instances": metrics[
                "unplaced_instances"
            ],
            "router_drc_status": (
                "VIOLATED"
                if metrics["router_drc_violations"] > 0
                else "NO REPORTED VIOLATIONS"
            ),
            "independent_signoff_verified": False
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

    output_dir = ROOT / "output" / "clock_physical"
    output_dir.mkdir(parents=True, exist_ok=True)

    files = sorted((ROOT / "sample_data").glob("*.json"))

    if not files:
        raise SystemExit("No input files found")

    print("===== CLOCK AND PHYSICAL INTELLIGENCE =====")

    for path in files:

        with path.open() as file:
            data = json.load(file)

        metrics = extract_metrics(data)
        report = analyze_clock_physical(metrics, rules)

        destination = output_dir / (
            report["run_id"] + "_clock_physical.json"
        )

        with destination.open("x") as file:
            json.dump(report, file, indent=2, allow_nan=False)

        print()
        print("Design:", report["design"])
        print("Run:", report["run_id"])
        print("Clock Count:", metrics["clock_count"])

        for clock in metrics["clocks"]:
            print(
                "Clock:", clock["name"],
                "| Frequency:", clock["frequency_mhz"], "MHz",
                "| Skew:", clock["skew_ps"], "ps",
                "| Ratio:", clock["skew_percent"], "%"
            )

        print("Routing Overflow:",
              metrics["routing_overflow_percent"], "%")

        print("Router DRC Violations:",
              metrics["router_drc_violations"])

        print("Unplaced Instances:",
              metrics["unplaced_instances"])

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
    print("CLOCK AND PHYSICAL INTELLIGENCE: PASS")


if __name__ == "__main__":
    main()
