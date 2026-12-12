import json
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import (
    Font, PatternFill, Alignment
)
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import CellIsRule

from unified_intelligence import build_unified_intelligence
from design_readiness import build_readiness
from rule_loader import load_rules

ROOT = Path(__file__).resolve().parent.parent

NAVY = "17365D"
WHITE = "FFFFFF"
BLUE = "EAF1F8"

STATUS_COLORS = {
    "CRITICAL": "FECACA",
    "HIGH": "FED7AA",
    "INFO": "DBEAFE",
    "PASS": "DCFCE7",
    "P0": "FECACA",
    "P1": "FED7AA",
    "P2": "DBEAFE",
    "CRITICAL ISSUES": "FECACA",
    "OPTIMIZATION REQUIRED": "FED7AA",
    "SCREENING PASSED": "DCFCE7",
    "NOT VERIFIED": "FEF3C7"
}


def create_sheet(wb, name, headers):

    ws = wb.create_sheet(name)
    ws.append(headers)

    return ws


def format_sheet(ws):

    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.sheet_properties.tabColor = NAVY

    for cell in ws[1]:
        cell.fill = PatternFill("solid", fgColor=NAVY)
        cell.font = Font(
            color=WHITE,
            bold=True,
            size=11
        )
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True
        )

    ws.row_dimensions[1].height = 34

    for row in ws.iter_rows(min_row=2):

        max_lines = 1

        for cell in row:

            cell.font = Font(size=11, color=NAVY)

            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True
            )

            if cell.row % 2 == 0:
                cell.fill = PatternFill(
                    "solid", fgColor=BLUE
                )

            if isinstance(cell.value, str):

                if cell.value in STATUS_COLORS:
                    cell.fill = PatternFill(
                        "solid",
                        fgColor=STATUS_COLORS[cell.value]
                    )
                    cell.font = Font(
                        bold=True, color=NAVY
                    )

                max_lines = max(
                    max_lines,
                    len(cell.value.splitlines()),
                    len(cell.value) // 45 + 1
                )

            elif isinstance(cell.value, float):
                cell.number_format = "0.0000"

        ws.row_dimensions[row[0].row].height = min(
            180, max(22, max_lines * 16)
        )

    for column in ws.columns:

        length = max(
            (
                max(
                    len(line)
                    for line in str(c.value or "").split("\n")
                )
                for c in column
            ),
            default=10
        )

        letter = get_column_letter(column[0].column)

        ws.column_dimensions[letter].width = min(
            55, max(14, length + 3)
        )


def add_chart(ws, title, column, anchor, unit):

    chart = BarChart()
    chart.type = "col"
    chart.title = title
    chart.y_axis.title = unit
    chart.x_axis.title = "Synthetic Design Run"
    chart.style = 10
    chart.width = 18
    chart.height = 9

    data = Reference(
        ws,
        min_col=column,
        min_row=1,
        max_row=ws.max_row
    )

    categories = Reference(
        ws,
        min_col=1,
        min_row=2,
        max_row=ws.max_row
    )

    chart.add_data(data, titles_from_data=True)
    chart.set_categories(categories)
    chart.legend = None

    ws.add_chart(chart, anchor)


def build_workbook(reports):

    wb = Workbook()
    wb.remove(wb.active)

    summary = create_sheet(
        wb, "Executive Summary",
        [
            "Run", "Design", "Data Origin", "Stage",
            "Readiness", "Critical", "High",
            "Open Findings", "Total Actions",
            "Signoff Status"
        ]
    )

    comparison = create_sheet(
        wb, "Design Comparison",
        [
            "Run", "Placement Density (%)",
            "Setup WNS (ps)", "Hold WNS (ps)",
            "Total Power (mW)", "Router DRC",
            "Routing Overflow (%)",
            "Critical Findings", "High Findings"
        ]
    )

    timing = create_sheet(
        wb, "Timing Analysis",
        [
            "Run", "Mode", "WNS (ns)", "WNS (ps)",
            "TNS (ns)", "Violating Paths",
            "Total Paths", "Violation (%)", "Status"
        ]
    )

    area = create_sheet(
        wb, "Area Analysis",
        [
            "Run", "Standard Cells", "Macros",
            "Total Instances", "Buffers", "Inverters",
            "Standard Cell Area (um2)",
            "Macro Area (um2)", "Total Area (um2)",
            "Macro Area (%)", "Buffer Inverter (%)",
            "Placement Density (%)"
        ]
    )

    power = create_sheet(
        wb, "Power Analysis",
        [
            "Run", "Internal (mW)", "Switching (mW)",
            "Leakage (mW)", "Total (mW)",
            "Internal (%)", "Switching (%)",
            "Leakage (%)", "Budget Verified"
        ]
    )

    clocks = create_sheet(
        wb, "Clock Analysis",
        [
            "Run", "Clock", "Period (ns)",
            "Frequency (MHz)", "Skew (ps)",
            "Skew Ratio (%)", "Latency (ns)"
        ]
    )

    physical = create_sheet(
        wb, "Physical Analysis",
        [
            "Run", "Routing Overflow (%)",
            "Router DRC Violations",
            "Unplaced Instances",
            "Independent Signoff Verified"
        ]
    )

    findings = create_sheet(
        wb, "Engineering Findings",
        [
            "Run", "Finding ID", "Domain",
            "Category", "Title", "Severity",
            "Priority", "Status", "Evidence",
            "Recommendations", "Root Cause Verified"
        ]
    )

    actions = create_sheet(
        wb, "Optimization Actions",
        [
            "Run", "Action ID", "Source Finding",
            "Title", "Category", "Priority",
            "Suggested Owner", "Status",
            "Investigation Steps", "Acceptance Criteria",
            "Automatic Execution"
        ]
    )

    provenance = create_sheet(
        wb, "Provenance",
        ["Run", "Property", "Value"]
    )

    for report, readiness in reports:

        m = report["design_metrics"]
        counts = report["severity_counts"]
        run = report["run_id"]

        summary.append([
            run, report["design"],
            report["data_origin"], report["stage"],
            readiness["readiness_status"],
            counts["CRITICAL"], counts["HIGH"],
            report["total_open_findings"],
            readiness["total_actions"],
            report["signoff_status"]
        ])

        comparison.append([
            run, m["placement_density_percent"],
            m["setup_wns_ps"], m["hold_wns_ps"],
            m["total_power_mw"],
            m["router_drc_violations"],
            m["routing_overflow_percent"],
            counts["CRITICAL"], counts["HIGH"]
        ])

        for mode in ("setup", "hold"):

            timing.append([
                run, mode.upper(),
                m[mode + "_wns_ns"],
                m[mode + "_wns_ps"],
                m[mode + "_tns_ns"],
                m[mode + "_violating_paths"],
                m[mode + "_total_paths"],
                m[mode + "_violation_percent"],
                m[mode + "_status"]
            ])

        area.append([
            run, m["standard_cells"], m["macros"],
            m["total_instances"], m["buffers"],
            m["inverters"],
            m["standard_cell_area_um2"],
            m["macro_area_um2"],
            m["total_area_um2"],
            m["macro_area_percent"],
            m["buffer_inverter_percent"],
            m["placement_density_percent"]
        ])

        power.append([
            run, m["internal_power_mw"],
            m["switching_power_mw"],
            m["leakage_power_mw"],
            m["total_power_mw"],
            m["internal_power_percent"],
            m["switching_power_percent"],
            m["leakage_power_percent"],
            False
        ])

        for clock in m["clocks"]:

            clocks.append([
                run, clock["name"],
                clock["period_ns"],
                clock["frequency_mhz"],
                clock["skew_ps"],
                clock["skew_percent"],
                clock["latency_ns"]
            ])

        physical.append([
            run,
            m["routing_overflow_percent"],
            m["router_drc_violations"],
            m["unplaced_instances"],
            False
        ])

        for finding in report["observations"]:

            findings.append([
                run,
                finding["finding_id"],
                finding["source_domain"],
                finding["category"],
                finding["title"],
                finding["severity"],
                finding["priority"],
                finding["status"],
                json.dumps(
                    finding["evidence"], indent=2
                ),
                "\n".join(finding["recommendations"]),
                finding["root_cause_verified"]
            ])

        for action in readiness["actions"]:

            actions.append([
                run,
                action["action_id"],
                action["source_finding_id"],
                action["title"],
                action["category"],
                action["priority"],
                action["suggested_owner"],
                action["status"],
                "\n".join(action["investigation_steps"]),
                "\n".join(action["acceptance_criteria"]),
                action["automatic_execution"]
            ])

        for key, value in report[
            "source_provenance"
        ].items():
            provenance.append([run, key, value])

        for key, value in report[
            "safety_policy"
        ].items():
            provenance.append([run, key, value])

        provenance.append([
            run, "readiness_source_sha256",
            readiness["source_report_sha256"]
        ])

    provenance.append([
        "ALL", "Disclaimer",
        "Entirely synthetic demonstration data. "
        "Illustrative screening rules only. "
        "Not a signoff or tapeout approval tool."
    ])

    provenance.append([
        "ALL", "Analysis Method",
        "Deterministic rule-based engineering analysis. "
        "No actual LLM inference."
    ])

    for ws in wb.worksheets:
        format_sheet(ws)

    negative_fill = PatternFill(
        "solid", fgColor="FECACA"
    )

    positive_fill = PatternFill(
        "solid", fgColor="DCFCE7"
    )

    for column in ("C", "D"):

        cell_range = (
            column + "2:" +
            column + str(comparison.max_row)
        )

        comparison.conditional_formatting.add(
            cell_range,
            CellIsRule(
                operator="lessThan",
                formula=["0"],
                fill=negative_fill
            )
        )

        comparison.conditional_formatting.add(
            cell_range,
            CellIsRule(
                operator="greaterThanOrEqual",
                formula=["0"],
                fill=positive_fill
            )
        )

    add_chart(
        comparison, "Placement Density",
        2, "A8", "%"
    )

    add_chart(
        comparison, "Setup WNS",
        3, "K8", "ps"
    )

    add_chart(
        comparison, "Total Power",
        5, "A26", "mW"
    )

    add_chart(
        comparison, "Router DRC Violations",
        6, "K26", "Violations"
    )

    return wb


def main():

    rules = load_rules()
    reports = []

    files = sorted(
        (ROOT / "sample_data").glob("*.json")
    )

    if not files:
        raise SystemExit("No synthetic input files found")

    for path in files:

        with path.open() as file:
            data = json.load(file)

        unified = build_unified_intelligence(
            data, rules
        )

        readiness = build_readiness(unified)

        reports.append((unified, readiness))

    wb = build_workbook(reports)

    output_dir = ROOT / "output" / "excel"
    output_dir.mkdir(parents=True, exist_ok=True)

    destination = (
        output_dir / "PD_Intelligence_Report.xlsx"
    )

    with destination.open("xb") as file:
        wb.save(file)

    verified = load_workbook(destination)

    expected_findings = sum(
        r["total_observations"] for r, _ in reports
    )

    expected_actions = sum(
        a["total_actions"] for _, a in reports
    )

    if len(verified.sheetnames) != 10:
        raise ValueError("Worksheet count mismatch")

    if (
        verified["Engineering Findings"].max_row - 1
        != expected_findings
    ):
        raise ValueError("Finding count mismatch")

    if (
        verified["Optimization Actions"].max_row - 1
        != expected_actions
    ):
        raise ValueError("Action count mismatch")

    chart_count = len(
        verified["Design Comparison"]._charts
    )

    if chart_count != 4:
        raise ValueError("Chart count mismatch")

    print("===== EXCEL REPORT GENERATION =====")
    print("Processed Designs:", len(reports))
    print("Total Worksheets:", len(verified.sheetnames))
    print("Engineering Findings:", expected_findings)
    print("Optimization Actions:", expected_actions)
    print("Comparison Charts:", chart_count)

    print()
    print("===== WORKSHEET VALIDATION =====")

    for ws in verified.worksheets:
        print(
            ws.title,
            "| Data Rows:", ws.max_row - 1,
            "| Columns:", ws.max_column
        )

    verified.close()

    print()
    print("Workbook Validation: PASS")
    print("EXCEL REPORT GENERATION: PASS")
    print("Report:", destination)


if __name__ == "__main__":
    main()
