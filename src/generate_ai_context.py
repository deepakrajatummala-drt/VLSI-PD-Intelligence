import json
from pathlib import Path

from unified_intelligence import (
    build_unified_intelligence,
    fingerprint
)
from design_readiness import build_readiness
from rule_loader import load_rules

ROOT = Path(__file__).resolve().parent.parent

SYSTEM_INSTRUCTIONS = [
    "Act as a physical design engineering analysis assistant.",
    "Use only the supplied synthetic engineering evidence.",
    "Separate observed facts from possible root causes.",
    "Do not invent missing timing or physical design metrics.",
    "Do not claim independent signoff or tapeout readiness.",
    "Do not recommend automatic ECO execution.",
    "Treat engineering thresholds as illustrative only.",
    "Identify missing evidence before proposing corrections."
]


def build_ai_context(report, readiness):

    if report["data_origin"] != "SYNTHETIC":
        raise ValueError("Only synthetic data is supported")

    if readiness["source_report_sha256"] != fingerprint(report):
        raise ValueError("Readiness provenance mismatch")

    m = report["design_metrics"]

    context = {
        "schema_version": "1.0",
        "context_type": "physical_design_engineering",
        "data_origin": "SYNTHETIC",
        "design": report["design"],
        "run_id": report["run_id"],
        "stage": report["stage"],
        "technology_nm": report["technology_nm"],

        "analysis_method": "DETERMINISTIC_RULE_BASED",

        "engineering_summary": {
            "readiness": readiness["readiness_status"],
            "screening_status": report["screening_status"],
            "severity_counts": report["severity_counts"],
            "total_observations": report["total_observations"],
            "open_findings": report["total_open_findings"],
            "total_actions": readiness["total_actions"]
        },

        "design_metrics": m,

        "engineering_findings": report["observations"],

        "priority_actions": [
            action for action in readiness["actions"]
            if action["priority"] in ("P0", "P1")
        ],

        "verification_actions": [
            action for action in readiness["actions"]
            if action["priority"] == "P2"
        ],

        "pending_verification": report[
            "pending_verification"
        ],

        "analysis_instructions": SYSTEM_INSTRUCTIONS,

        "requested_analysis": [
            "Summarize the current design condition.",
            "Identify the highest priority engineering issues.",
            "Explain the evidence supporting each finding.",
            "Suggest possible investigation directions.",
            "Describe timing, power and area tradeoffs.",
            "Identify missing verification evidence.",
            "Propose a prioritized investigation plan."
        ],

        "expected_response_structure": {
            "executive_summary": "string",
            "observed_facts": "list",
            "possible_root_causes": "list",
            "recommended_investigations": "list",
            "engineering_tradeoffs": "list",
            "missing_evidence": "list",
            "prioritized_action_plan": "list",
            "limitations": "list"
        },

        "source_provenance": {
            **report["source_provenance"],
            "unified_report_sha256": fingerprint(report),
            "readiness_report_sha256": fingerprint(readiness)
        },

        "safety_policy": {
            "synthetic_data_only": True,
            "external_api_called": False,
            "actual_llm_inference": False,
            "ai_response_generated": False,
            "root_cause_verified": False,
            "independent_signoff_verified": False,
            "tapeout_approval": False,
            "automatic_eco_authorized": False
        }
    }

    return context


def build_prompt(context):

    instructions = "\n".join(
        "- " + item
        for item in context["analysis_instructions"]
    )

    tasks = "\n".join(
        "- " + item
        for item in context["requested_analysis"]
    )

    return (
        "PHYSICAL DESIGN ENGINEERING CONTEXT\n"
        "SYNTHETIC DEMONSTRATION ONLY\n"
        "STATUS: PROMPT PREPARED, NOT EXECUTED\n\n"
        "===== ANALYSIS INSTRUCTIONS =====\n"
        + instructions
        + "\n\n===== REQUESTED ANALYSIS =====\n"
        + tasks
        + "\n\n===== STRUCTURED ENGINEERING EVIDENCE =====\n"
        + json.dumps(context, indent=2, allow_nan=False)
        + "\n"
    )


def main():

    rules = load_rules()

    output_dir = ROOT / "output" / "ai_context"
    output_dir.mkdir(parents=True, exist_ok=True)

    files = sorted(
        (ROOT / "sample_data").glob("*.json")
    )

    if not files:
        raise SystemExit("No synthetic input files found")

    print("===== AI-READY CONTEXT GENERATION =====")

    total_findings = 0
    total_actions = 0

    for path in files:

        with path.open() as file:
            data = json.load(file)

        report = build_unified_intelligence(data, rules)
        readiness = build_readiness(report)

        context = build_ai_context(report, readiness)
        prompt = build_prompt(context)

        run = context["run_id"]

        json_path = output_dir / (
            run + "_ai_context.json"
        )

        prompt_path = output_dir / (
            run + "_engineering_prompt.txt"
        )

        with json_path.open("x", encoding="utf-8") as file:
            json.dump(
                context, file,
                indent=2, allow_nan=False
            )

        with prompt_path.open("x", encoding="utf-8") as file:
            file.write(prompt)

        with json_path.open() as file:
            verified = json.load(file)

        if verified != context:
            raise ValueError("Context validation failed")

        if prompt_path.read_text(
            encoding="utf-8"
        ) != prompt:
            raise ValueError("Prompt validation failed")

        findings = len(context["engineering_findings"])

        priority_actions = len(context["priority_actions"])

        verification_actions = len(
            context["verification_actions"]
        )

        total_findings += findings

        total_actions += (
            priority_actions + verification_actions
        )

        print()
        print("Design:", context["design"])
        print("Run:", run)
        print("Engineering Findings:", findings)
        print("Priority Actions:", priority_actions)
        print("Verification Actions:", verification_actions)
        print("Context Fields:", len(context))
        print("Prompt Characters:", len(prompt))
        print("External API Called: False")
        print("Actual LLM Inference: False")
        print("Context Validation: PASS")

    print()
    print("===== CONTEXT GENERATION SUMMARY =====")
    print("Processed Designs:", len(files))
    print("JSON Context Files:", len(files))
    print("Prepared Prompt Files:", len(files))
    print("Total Engineering Findings:", total_findings)
    print("Total Actions:", total_actions)
    print("External API Calls: 0")
    print("AI Inference Executions: 0")
    print("AI-READY CONTEXT GENERATION: PASS")


if __name__ == "__main__":
    main()
