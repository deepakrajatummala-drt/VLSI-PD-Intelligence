import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def validate_design(data):

    results = []

    def check(name, condition):
        results.append({
            "check": name,
            "status": "PASS" if condition else "FAIL"
        })

    def count(value):
        return type(value) is int and value >= 0

    def number(value):
        return (
            type(value) in (int, float)
            and math.isfinite(value)
        )

    project = data["project"]
    area = data["area"]
    power = data["power"]
    physical = data["physical"]
    clocks = data["clocks"]

    check("Schema version",
          data["schema_version"] == "1.0")

    check("Synthetic data origin",
          data["data_origin"] == "SYNTHETIC")

    check("Technology node",
          number(project["technology_nm"])
          and project["technology_nm"] > 0)

    check("Configured clock period",
          number(project["clock_period_ns"])
          and project["clock_period_ns"] > 0)

    check("Cell counts",
          all(count(area[k]) for k in (
              "standard_cells", "macros",
              "buffers", "inverters")))

    check("Cell count relationship",
          area["buffers"] + area["inverters"]
          <= area["standard_cells"])

    check("Area values",
          all(number(area[k]) and area[k] >= 0
              for k in (
                  "standard_cell_area_um2",
                  "macro_area_um2",
                  "total_area_um2")))

    check("Area reconciliation",
          math.isclose(
              area["standard_cell_area_um2"]
              + area["macro_area_um2"],
              area["total_area_um2"],
              rel_tol=0,
              abs_tol=0.001))

    check("Placement density",
          0 <= area["placement_density_percent"] <= 100)

    for mode in ("setup", "hold"):

        timing = data["timing"][mode]

        wns = timing["wns_ns"]
        tns = timing["tns_ns"]
        violations = timing["violating_paths"]
        total = timing["total_paths"]

        check(mode + " numeric values",
              number(wns) and number(tns))

        check(mode + " path counts",
              count(violations)
              and count(total)
              and violations <= total)

        check(mode + " TNS sign", tns <= 0)

        if violations == 0:
            consistent = wns >= 0 and tns == 0
        else:
            consistent = (
                wns < 0
                and tns < 0
                and violations * wns - 1e-6
                <= tns <= wns + 1e-6
            )

        check(mode + " timing consistency", consistent)

    check("Power values",
          all(number(power[k]) and power[k] >= 0
              for k in (
                  "internal_mw",
                  "switching_mw",
                  "leakage_mw",
                  "total_mw")))

    check("Power reconciliation",
          math.isclose(
              power["internal_mw"]
              + power["switching_mw"]
              + power["leakage_mw"],
              power["total_mw"],
              rel_tol=0,
              abs_tol=0.001))

    names = [clock["name"] for clock in clocks]

    check("Unique clock names",
          len(names) > 0
          and all(isinstance(n, str) and n.strip()
                  for n in names)
          and len(names) == len(set(names)))

    check("Clock periods",
          all(number(c["period_ns"])
              and c["period_ns"] > 0
              for c in clocks))

    check("Clock skew",
          all(number(c["skew_ns"])
              and c["skew_ns"] >= 0
              for c in clocks))

    check("Clock latency",
          all(number(c["latency_ns"])
              for c in clocks))

    check("Routing overflow",
          0 <= physical["routing_overflow_percent"] <= 100)

    check("Router DRC count",
          count(physical["router_drc_violations"]))

    check("Unplaced instance count",
          count(physical["unplaced_instances"]))

    for key in (
        "independent_signoff_verified",
        "tapeout_approval",
        "actual_llm_inference"
    ):
        check(key, data["verification"][key] is False)

    return results


def main():

    files = sorted((ROOT / "sample_data").glob("*.json"))

    if not files:
        raise SystemExit("No synthetic data files found")

    total_checks = 0
    total_failed = 0

    print("===== ENGINEERING DATA VALIDATION =====")

    for path in files:

        with path.open() as file:
            data = json.load(file)

        results = validate_design(data)

        failed = [
            r for r in results if r["status"] == "FAIL"
        ]

        total_checks += len(results)
        total_failed += len(failed)

        print()
        print("Design:", data["project"]["name"])
        print("Run:", data["project"]["run_id"])
        print("Total Checks:", len(results))
        print("Passed:", len(results) - len(failed))
        print("Failed:", len(failed))

        for result in failed:
            print("FAILED:", result["check"])

        print("Status:", "FAIL" if failed else "PASS")

    print()
    print("===== VALIDATION SUMMARY =====")
    print("Design Runs:", len(files))
    print("Total Checks:", total_checks)
    print("Passed:", total_checks - total_failed)
    print("Failed:", total_failed)
    print("Overall Validation:",
          "FAIL" if total_failed else "PASS")

    if total_failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
