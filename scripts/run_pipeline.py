import json
import sys
import shutil
import hashlib
import subprocess
import time

from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent.parent

STAGES = [
    ("01", "Synthetic Data Generation",
     "generate_synthetic_data.py"),

    ("02", "Engineering Data Validation",
     "validate_data.py"),

    ("03", "Metric Extraction",
     "extract_metrics.py"),

    ("04", "Engineering Rule Validation",
     "rule_loader.py"),

    ("05", "Timing Intelligence",
     "timing_intelligence.py"),

    ("06", "Area and Power Intelligence",
     "area_power_intelligence.py"),

    ("07", "Clock and Physical Intelligence",
     "clock_physical_intelligence.py"),

    ("08", "Unified Engineering Intelligence",
     "unified_intelligence.py"),

    ("09", "Design Readiness and Action Plan",
     "design_readiness.py"),

    ("10", "Excel Report Generation",
     "generate_excel_report.py"),

    ("11", "HTML Dashboard Generation",
     "generate_html_dashboard.py"),

    ("12", "AI-Ready Context Generation",
     "generate_ai_context.py")
]


def utc_now():

    return datetime.now(timezone.utc).isoformat()


def file_sha256(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def execute_stage(stage, workspace, log_dir):

    stage_id, name, script = stage

    print()
    print("=" * 65)
    print("STAGE", stage_id, "|", name)
    print("=" * 65)

    start = time.perf_counter()

    result = subprocess.run(
        [
            sys.executable,
            str(workspace / "src" / script)
        ],
        cwd=workspace,
        capture_output=True,
        text=True
    )

    elapsed = round(
        time.perf_counter() - start, 3
    )

    log_path = log_dir / (
        stage_id + "_" + script.replace(".py", ".log")
    )

    log_path.write_text(
        result.stdout + "\n" + result.stderr,
        encoding="utf-8"
    )

    if result.stdout:
        print(result.stdout.rstrip())

    if result.stderr:
        print(result.stderr.rstrip())

    status = (
        "PASS" if result.returncode == 0
        else "FAIL"
    )

    print("Stage Status:", status)
    print("Runtime:", elapsed, "seconds")

    return {
        "stage_id": stage_id,
        "name": name,
        "script": script,
        "status": status,
        "return_code": result.returncode,
        "runtime_seconds": elapsed,
        "log_file": str(
            log_path.relative_to(workspace)
        )
    }


def validate_outputs(workspace):

    expected = [
        "output/excel/PD_Intelligence_Report.xlsx",
        "output/html/index.html"
    ]

    for run in ("run_a", "run_b", "run_c"):

        expected.extend([
            f"sample_data/{run}.json",

            f"output/extracted/{run}_metrics.json",

            f"output/timing/"
            f"{run}_timing_intelligence.json",

            f"output/area_power/"
            f"{run}_area_power.json",

            f"output/clock_physical/"
            f"{run}_clock_physical.json",

            f"output/unified/"
            f"{run}_unified_intelligence.json",

            f"output/readiness/"
            f"{run}_readiness.json",

            f"output/ai_context/"
            f"{run}_ai_context.json",

            f"output/ai_context/"
            f"{run}_engineering_prompt.txt"
        ])

    inventory = []

    for relative_path in expected:

        path = workspace / relative_path

        if not path.is_file():
            raise ValueError(
                "Missing output: " + relative_path
            )

        if path.stat().st_size == 0:
            raise ValueError(
                "Empty output: " + relative_path
            )

        inventory.append({
            "path": relative_path,
            "size_bytes": path.stat().st_size,
            "sha256": file_sha256(path)
        })

    return inventory


def main():

    pipeline_start = time.perf_counter()

    run_id = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    workspace = (
        ROOT / "output" / "pipeline_runs" / run_id
    )

    workspace.mkdir(
        parents=True, exist_ok=False
    )

    # Use only independently created public-safe
    # source modules and illustrative rules.

    shutil.copytree(
        ROOT / "src",
        workspace / "src",
        ignore=shutil.ignore_patterns(
            "__pycache__", "*.pyc"
        )
    )

    shutil.copytree(
        ROOT / "rules",
        workspace / "rules"
    )

    if (ROOT / "config").is_dir():

        shutil.copytree(
            ROOT / "config",
            workspace / "config"
        )

    (workspace / "sample_data").mkdir()
    (workspace / "output").mkdir()

    log_dir = workspace / "logs"
    log_dir.mkdir()

    manifest = {
        "schema_version": "1.0",
        "pipeline_run_id": run_id,
        "started_at_utc": utc_now(),
        "data_origin": "SYNTHETIC",
        "python_version": sys.version.split()[0],
        "total_stages": len(STAGES),
        "stages": [],
        "output_inventory": [],
        "pipeline_status": "RUNNING",
        "actual_llm_inference": False,
        "independent_signoff_verified": False,
        "tapeout_approval": False
    }

    print("===== VLSI PD INTELLIGENCE PIPELINE =====")
    print("Pipeline Run ID:", run_id)
    print("Data Origin: SYNTHETIC")
    print("Total Stages:", len(STAGES))

    try:

        for stage in STAGES:

            result = execute_stage(
                stage, workspace, log_dir
            )

            manifest["stages"].append(result)

            if result["status"] != "PASS":

                raise RuntimeError(
                    "Stage failed: " + result["name"]
                )

        manifest["output_inventory"] = (
            validate_outputs(workspace)
        )

        manifest["pipeline_status"] = "PASS"

    except Exception as error:

        manifest["pipeline_status"] = "FAIL"
        manifest["error"] = str(error)

        print("PIPELINE ERROR:", error)

    finally:

        manifest["finished_at_utc"] = utc_now()

        manifest["runtime_seconds"] = round(
            time.perf_counter() - pipeline_start,
            3
        )

        manifest_path = (
            workspace / "pipeline_manifest.json"
        )

        manifest_path.write_text(
            json.dumps(manifest, indent=2),
            encoding="utf-8"
        )

    passed = sum(
        stage["status"] == "PASS"
        for stage in manifest["stages"]
    )

    print()
    print("===== PIPELINE EXECUTION SUMMARY =====")

    for stage in manifest["stages"]:

        print(
            stage["stage_id"],
            "|", stage["name"],
            "|", stage["status"],
            "|", stage["runtime_seconds"], "s"
        )

    print()
    print("Total Stages:", len(STAGES))
    print("Passed Stages:", passed)

    print(
        "Failed Stages:",
        sum(
            s["status"] == "FAIL"
            for s in manifest["stages"]
        )
    )

    print(
        "Verified Output Files:",
        len(manifest["output_inventory"])
    )

    print(
        "Total Runtime:",
        manifest["runtime_seconds"],
        "seconds"
    )

    print("Actual LLM Inference: False")
    print("Pipeline Manifest:", manifest_path)
    print("Workspace:", workspace)
    print("PIPELINE STATUS:", manifest["pipeline_status"])

    if manifest["pipeline_status"] != "PASS":
        sys.exit(1)


if __name__ == "__main__":
    main()
