# VLSI Physical Design Intelligence Platform

An independent AI-ready engineering analytics platform for VLSI Physical Design.

## Project Highlights

- 12 automated pipeline stages
- 3 synthetic design scenarios
- 49 metric fields per design
- 33 engineering findings
- 29 optimization and verification actions
- 10 Excel worksheets
- 4 comparison charts
- Interactive offline HTML dashboard
- 28 automated tests passed

## Technology Stack

Python, JSON, OpenPyXL, HTML, CSS, JavaScript, unittest and Git.

## Installation

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt

## Run Pipeline

    .venv/bin/python scripts/run_pipeline.py

## Run Tests

    .venv/bin/python -m unittest discover -s tests -v

## Performance

- Pipeline execution: 1.992 seconds
- Automated tests: 28/28 passed
- Test runtime: 0.213 seconds

Results apply only to the local synthetic dataset.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Engineering Methodology](docs/ENGINEERING_METHODOLOGY.md)
- [Validation](docs/VALIDATION.md)

## Disclaimer

All design data is synthetic.
Engineering rules are illustrative.
No proprietary data or employer-owned code is included.
No actual LLM inference or independent signoff is performed.

## Author

Deepak Thummala

Physical Design Engineering | VLSI | Python Automation
