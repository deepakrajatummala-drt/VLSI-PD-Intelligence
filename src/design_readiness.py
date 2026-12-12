import json
from pathlib import Path
from collections import Counter

from unified_intelligence import (
    build_unified_intelligence,
    fingerprint
)
from rule_loader import load_rules

ROOT = Path(__file__).resolve().parent.parent

OWNERS = {
    "Timing": "STA / Physical Design",
    "Placement": "Physical Design",
    "Area": "Physical Design",
    "Power": "Power Analysis",
    "Clock": "Clock Tree / Physical Design",
    "Routing": "Physical Design",
    "DRC": "Physical Verification"
}


def acceptance_criteria(finding):

    category = finding["category"]

    if category == "Timing":
        return [
            "WNS >= 0 ps",
            "TNS = 0 ns",
            "Violating paths = 0",
            "Verify applicable timing modes and corners"
        ]

    if category == "DRC":
        return [
            "Router DRC violations = 0",
            "Complete independent DRC verification"
        ]

    if finding["finding_id"] == "PHYSICAL_UNPLACED":
        return [
            "Unplaced instances = 0",
            "Verify complete placement legality"
        ]

    return [
        "Re-evaluate against configured screening limits",
        "Verify timing, power and physical tradeoffs",
        "Document supporting engineering evidence"
    ]


def build_readiness(report):

    if report["data_origin"] != "SYNTHETIC":
        raise ValueError("Unsupported data origin")

    counts = report["severity_counts"]

    if counts["CRITICAL"] > 0:
        readiness = "CRITICAL ISSUES"

    elif counts["HIGH"] > 0:
        readiness = "OPTIMIZATION REQUIRED"

    elif report["screening_status"] == "INCOMPLETE EVIDENCE":
        readiness = "INCOMPLETE EVIDENCE"

    else:
        readiness = "SCREENING PASSED"

    actions = []

    for finding in report["open_findings"]:

        actions.append({
            "action_id": "ACTION_" + finding["finding_id"],
            "source_finding_id": finding["finding_id"],
            "title": finding["title"],
            "category": finding["category"],
            "priority": finding["priority"],
            "severity": finding["severity"],
            "suggested_owner": OWNERS.get(
                finding["category"], "Engineering"
            ),
            "status": "OPEN",
            "evidence": finding["evidence"],
            "investigation_steps": finding["recommendations"],
            "acceptance_criteria": acceptance_criteria(finding),
            "root_cause_verified": False,
            "automatic_execution": False
        })

    for index, requirement in enumerate(
        report["pending_verification"], 1
    ):

        actions.append({
            "action_id": "VERIFY_" + str(index).zfill(2),
            "source_finding_id": None,
            "title": requirement,
            "category": "Verification",
            "priority": "P2",
            "severity": "INFO",
            "suggested_owner": "Relevant Engineering Team",
            "status": "PENDING VERIFICATION",
            "evidence": {},
            "investigation_steps": [
                "Collect applicable verification evidence.",
                "Review results against approved requirements."
            ],
            "acceptance_criteria": [
                "Document and review verification results."
            ],
            "root_cause_verified": False,
            "automatic_execution": False
        })

    order = {"P0": 0, "P1": 1, "P2": 2}

    actions.sort(
        key=lambda a: (
            order[a["priority"]],
            a["action_id"]
        )
    )

    ids = [a["action_id"] for a in actions]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate action identifiers")

    priority_counts = Counter(
        a["priority"] for a in actions
    )

    return {
        "schema_version": "1.0",
        "report_type": "design_readiness_action_plan",
        "data_origin": "SYNTHETIC",
        "design": report["design"],
        "run_id": report["run_id"],
        "source_report_sha256": fingerprint(report),
        "readiness_status": readiness,
        "screening_status": report["screening_status"],
        "severity_counts": counts,
        "total_observations": report["total_observations"],
        "engineering_actions": report["total_open_findings"],
        "verification_actions": len(
            report["pending_verification"]
        ),
        "total_actions": len(actions),
        "priority_counts": {
            p: priority_counts.get(p, 0)
            for p in ("P0", "P1", "P2")
        },
        "actions": actions,
        "signoff_status": "NOT VERIFIED",
        "independent_signoff_verified": False,
        "tapeout_approval": False,
        "actual_llm_inference": False,
        "automatic_eco_authorized": False
    }


def main():

    rules = load_rules()

    output_dir = ROOT / "output" / "readiness"
    output_dir.mkdir(parents=True, exist_ok=True)

    files = sorted((ROOT / "sample_data").glob("*.json"))

    if not files:
        raise SystemExit("No synthetic input files found")

    total_actions = 0
    total_engineering = 0
    total_verification = 0

    print("===== DESIGN READINESS AND ACTION PLAN =====")

    for path in files:

        with path.open() as file:
            data = json.load(file)

        unified = build_unified_intelligence(data, rules)
        report = build_readiness(unified)

        destination = output_dir / (
            report["run_id"] + "_readiness.json"
        )

        with destination.open("x") as file:
            json.dump(
                report, file,
                indent=2, allow_nan=False
            )

        total_actions += report["total_actions"]
        total_engineering += report["engineering_actions"]
        total_verification += report["verification_actions"]

        print()
        print("Design:", report["design"])
        print("Run:", report["run_id"])
        print("Readiness:", report["readiness_status"])
        print("Engineering Actions:",
              report["engineering_actions"])
        print("Verification Actions:",
              report["verification_actions"])
        print("Total Actions:", report["total_actions"])
        print("Priority Counts:", report["priority_counts"])
        print("Signoff:", report["signoff_status"])

        for action in report["actions"]:
            print(
                action["priority"],
                "|", action["title"],
                "|", action["status"]
            )

        print("Action Plan: PASS")

    print()
    print("===== READINESS SUMMARY =====")
    print("Processed Designs:", len(files))
    print("Engineering Actions:", total_engineering)
    print("Verification Actions:", total_verification)
    print("Total Actions:", total_actions)
    print("DESIGN READINESS: PASS")


if __name__ == "__main__":
    main()
