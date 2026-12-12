import json
import hashlib
from pathlib import Path
from collections import Counter

from extract_metrics import extract_metrics
from rule_loader import load_rules, rule_fingerprint
from timing_intelligence import analyze_timing
from area_power_intelligence import analyze_area_power
from clock_physical_intelligence import analyze_clock_physical

ROOT = Path(__file__).resolve().parent.parent

SEVERITY_ORDER = {
    "CRITICAL": 0,
    "HIGH": 1,
    "INFO": 2,
    "PASS": 3
}


def fingerprint(data):
    canonical = json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False
    )

    return hashlib.sha256(
        canonical.encode("utf-8")
    ).hexdigest()


def build_unified_intelligence(data, rules):

    metrics = extract_metrics(data)

    if metrics["data_origin"] != "SYNTHETIC":
        raise ValueError("Only synthetic data is supported")

    domains = {
        "timing": analyze_timing(metrics, rules),
        "area_power": analyze_area_power(metrics, rules),
        "clock_physical": analyze_clock_physical(metrics, rules)
    }

    observations = []

    for domain, report in domains.items():

        if report["design"] != metrics["design"]:
            raise ValueError("Design metadata mismatch")

        if report["run_id"] != metrics["run_id"]:
            raise ValueError("Run metadata mismatch")

        if report["rule_sha256"] != rule_fingerprint(rules):
            raise ValueError("Rule fingerprint mismatch")

        if report["total_observations"] != len(
            report["observations"]
        ):
            raise ValueError("Observation count mismatch")

        for finding in report["observations"]:

            observation = dict(finding)
            observation["source_domain"] = domain

            observations.append(observation)

    ids = [o["finding_id"] for o in observations]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate finding identifiers")

    observations.sort(
        key=lambda o: (
            SEVERITY_ORDER[o["severity"]],
            o["finding_id"]
        )
    )

    counts = Counter(
        o["severity"] for o in observations
    )

    severity_counts = {
        level: counts.get(level, 0)
        for level in SEVERITY_ORDER
    }

    open_findings = [
        o for o in observations
        if o["priority"] is not None
    ]

    pending_verification = [
        "Complete timing mode and corner coverage",
        "Detailed timing path investigation",
        "Power budget and activity verification",
        "Detailed placement legality verification",
        "Independent DRC and LVS verification",
        "Signal integrity verification",
        "IR drop and electromigration verification"
    ]

    if open_findings:
        screening_status = "ISSUES IDENTIFIED"

    elif any(
        o["status"] == "NOT VERIFIED"
        for o in observations
    ):
        screening_status = "INCOMPLETE EVIDENCE"

    else:
        screening_status = "NO SCREENING ISSUES"

    return {
        "schema_version": "1.0",
        "report_type": "unified_engineering_intelligence",
        "data_origin": "SYNTHETIC",
        "design": metrics["design"],
        "run_id": metrics["run_id"],
        "stage": metrics["stage"],
        "technology_nm": metrics["technology_nm"],
        "analysis_status": "COMPLETE",
        "screening_status": screening_status,
        "source_provenance": {
            "input_sha256": fingerprint(data),
            "rule_sha256": rule_fingerprint(rules),
            "rule_version": rules["version"],
            "rule_qualification": rules["qualification"]
        },
        "design_metrics": metrics,
        "domain_intelligence": domains,
        "total_observations": len(observations),
        "severity_counts": severity_counts,
        "observations": observations,
        "total_open_findings": len(open_findings),
        "open_findings": open_findings,
        "pending_verification": pending_verification,
        "signoff_status": "NOT VERIFIED",
        "safety_policy": {
            "synthetic_data_only": True,
            "independent_signoff_verified": False,
            "tapeout_approval": False,
            "actual_llm_inference": False,
            "automatic_eco_authorized": False
        }
    }


def main():

    rules = load_rules()

    output_dir = ROOT / "output" / "unified"
    output_dir.mkdir(parents=True, exist_ok=True)

    files = sorted((ROOT / "sample_data").glob("*.json"))

    if not files:
        raise SystemExit("No input files found")

    print("===== UNIFIED ENGINEERING INTELLIGENCE =====")

    total_observations = 0
    total_open_findings = 0

    for path in files:

        with path.open() as file:
            data = json.load(file)

        report = build_unified_intelligence(data, rules)

        destination = output_dir / (
            report["run_id"] + "_unified_intelligence.json"
        )

        with destination.open("x") as file:
            json.dump(
                report, file,
                indent=2, allow_nan=False
            )

        total_observations += report["total_observations"]
        total_open_findings += report["total_open_findings"]

        print()
        print("Design:", report["design"])
        print("Run:", report["run_id"])
        print("Integrated Modules:",
              len(report["domain_intelligence"]))
        print("Metric Fields:",
              len(report["design_metrics"]))
        print("Total Observations:",
              report["total_observations"])
        print("Severity Counts:",
              report["severity_counts"])
        print("Open Findings:",
              report["total_open_findings"])
        print("Screening Status:",
              report["screening_status"])
        print("Signoff Status:",
              report["signoff_status"])

        for finding in report["open_findings"]:
            print(
                finding["priority"],
                "|", finding["severity"],
                "|", finding["title"]
            )

        print("Integration: PASS")

    print()
    print("===== INTEGRATION SUMMARY =====")
    print("Processed Designs:", len(files))
    print("Total Observations:", total_observations)
    print("Total Open Findings:", total_open_findings)
    print("UNIFIED INTELLIGENCE: PASS")


if __name__ == "__main__":
    main()
