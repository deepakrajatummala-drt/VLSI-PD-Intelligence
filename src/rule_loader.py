import json
import math
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULE_FILE = ROOT / "rules" / "engineering_rules.json"


def load_rules(path=RULE_FILE):

    with Path(path).open() as file:
        rules = json.load(file)

    if rules["schema_version"] != "1.0":
        raise ValueError("Unsupported rule schema")

    if rules["qualification"] != "ILLUSTRATIVE_ONLY":
        raise ValueError("Invalid rule qualification")

    def numeric(section, key):

        value = rules[section][key]

        if (
            type(value) not in (int, float)
            or not math.isfinite(value)
        ):
            raise ValueError(
                "Invalid threshold: " + section + "." + key
            )

        return value

    pairs = [
        ("placement", "density"),
        ("clock", "skew"),
        ("routing", "overflow"),
        ("area", "macro"),
        ("area", "buffer_inverter")
    ]

    for section, prefix in pairs:

        warning = numeric(
            section, prefix + "_warning_percent"
        )

        critical = numeric(
            section, prefix + "_critical_percent"
        )

        if not 0 <= warning < critical <= 100:
            raise ValueError(
                "Invalid threshold range: " + prefix
            )

    closure = numeric("timing", "closure_wns_ps")

    if closure != 0:
        raise ValueError("Timing closure threshold must be zero")

    for mode in ("setup", "hold"):

        critical = numeric(
            "timing", mode + "_critical_wns_ps"
        )

        if critical >= closure:
            raise ValueError(
                "Invalid timing threshold: " + mode
            )

    warning = numeric("drc", "warning_count")
    critical = numeric("drc", "critical_count")

    if not (
        type(warning) is int
        and type(critical) is int
        and 1 <= warning < critical
    ):
        raise ValueError("Invalid DRC thresholds")

    return rules


def rule_fingerprint(rules):

    canonical = json.dumps(
        rules,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False
    )

    return hashlib.sha256(
        canonical.encode("utf-8")
    ).hexdigest()


def main():

    rules = load_rules()

    domains = [
        "timing", "placement", "clock",
        "routing", "drc", "area"
    ]

    print("===== ENGINEERING RULE VALIDATION =====")
    print("Rule Set:", rules["rule_set"])
    print("Version:", rules["version"])
    print("Qualification:", rules["qualification"])
    print()

    total = 0

    for domain in domains:

        print(domain.upper())

        for key, value in rules[domain].items():
            print(" ", key, ":", value)
            total += 1

        print()

    print("Engineering Domains:", len(domains))
    print("Configured Thresholds:", total)
    print("Rule SHA256:", rule_fingerprint(rules))
    print("Rule Validation: PASS")


if __name__ == "__main__":
    main()
