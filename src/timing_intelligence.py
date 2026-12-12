import json
from pathlib import Path

from rule_loader import load_rules, rule_fingerprint
from extract_metrics import extract_metrics

ROOT = Path(__file__).resolve().parent.parent


def analyze_timing(metrics, rules):

    observations = []

    for mode in ("setup", "hold"):

        wns = metrics[mode + "_wns_ps"]
        tns = metrics[mode + "_tns_ns"]
        violations = metrics[mode + "_violating_paths"]
        total = metrics[mode + "_total_paths"]
        percentage = metrics[mode + "_violation_percent"]

        threshold = rules["timing"][
            mode + "_critical_wns_ps"
        ]

        closure = rules["timing"]["closure_wns_ps"]

        evidence = {
            "wns_ps": wns,
            "tns_ns": tns,
            "violating_paths": violations,
            "total_paths": total,
            "violation_percent": percentage,
            "critical_threshold_ps": threshold
        }

        recommendations = []

        if total == 0:

            severity = "INFO"
            priority = None
            status = "NOT VERIFIED"

            title = mode.title() + " Path Coverage Missing"

            recommendations = [
                "Verify timing constraints and path coverage."
            ]

        elif wns < closure or tns < 0 or violations > 0:

            severity = (
                "CRITICAL" if wns <= threshold else "HIGH"
            )

            priority = (
                "P0" if severity == "CRITICAL" else "P1"
            )

            status = "VIOLATED"

            title = mode.title() + " Timing Not Closed"

            if mode == "setup":

                recommendations = [
                    "Inspect the worst setup timing paths.",
                    "Separate cell delay from net delay.",
                    "Review logic depth and high-fanout nets.",
                    "Evaluate sizing, buffering and placement.",
                    "Recheck hold timing after optimization."
                ]

            else:

                recommendations = [
                    "Inspect minimum-delay timing paths.",
                    "Review launch and capture clock latency.",
                    "Evaluate targeted delay-cell insertion.",
                    "Check available setup timing margin.",
                    "Revalidate all applicable timing corners."
                ]

        else:

            severity = "PASS"
            priority = None
            status = "MET"

            title = mode.title() + " Timing Requirements Met"

            recommendations = [
                "Preserve timing margin during later changes.",
                "Verify all applicable modes and corners."
            ]

        observations.append({
            "finding_id": "TIMING_" + mode.upper(),
            "category": "Timing",
            "mode": mode,
            "title": title,
            "status": status,
            "severity": severity,
            "priority": priority,
            "evidence": evidence,
            "recommendations": recommendations,
            "root_cause_verified": False,
            "automatic_eco_authorized": False
        })

    severity_counts = {
        level: sum(
            o["severity"] == level for o in observations
        )
        for level in ("CRITICAL", "HIGH", "INFO", "PASS")
    }

    timing_met = all(
        o["status"] == "MET" for o in observations
    )

    return {
        "schema_version": "1.0",
        "report_type": "timing_intelligence",
        "data_origin": "SYNTHETIC",
        "design": metrics["design"],
        "run_id": metrics["run_id"],
        "rule_sha256": rule_fingerprint(rules),
        "timing_status": (
            "MET" if timing_met else
            "VIOLATED" if any(
                o["status"] == "VIOLATED"
                for o in observations
            ) else "NOT VERIFIED"
        ),
        "total_observations": len(observations),
        "severity_counts": severity_counts,
        "observations": observations,
        "independent_signoff_verified": False,
        "tapeout_approval": False,
        "actual_llm_inference": False
    }


def main():

    rules = load_rules()

    output_dir = ROOT / "output" / "timing"
    output_dir.mkdir(parents=True, exist_ok=True)

    files = sorted((ROOT / "sample_data").glob("*.json"))

    if not files:
        raise SystemExit("No input files found")

    print("===== TIMING INTELLIGENCE =====")

    for path in files:

        with path.open() as file:
            data = json.load(file)

        metrics = extract_metrics(data)
        report = analyze_timing(metrics, rules)

        destination = output_dir / (
            report["run_id"] + "_timing_intelligence.json"
        )

        with destination.open("x") as file:
            json.dump(
                report, file,
                indent=2, allow_nan=False
            )

        print()
        print("Design:", report["design"])
        print("Run:", report["run_id"])
        print("Timing Status:", report["timing_status"])

        for finding in report["observations"]:

            print(
                finding["severity"],
                "|", finding["title"],
                "| WNS:",
                finding["evidence"]["wns_ps"], "ps",
                "| Priority:", finding["priority"]
            )

        print("Severity Counts:", report["severity_counts"])
        print("Analysis: PASS")

    print()
    print("Processed Designs:", len(files))
    print("TIMING INTELLIGENCE: PASS")


if __name__ == "__main__":
    main()
