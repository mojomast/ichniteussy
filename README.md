# Ichnite — Ichnology for Code Trace Fossil Analysis

Ichnite applies paleoichnology — the study of trace fossils, their morphology, taxonomy, facies, taphonomy, and ethology — to static code analysis. It treats logs as preserved burrow systems, flaky test histories as locomotion trackways, commit churn as sediment bioturbation, and CI failures as mass-mortality event beds.

## Overview

Traditional static analysis tools parse abstract syntax trees and measure cyclomatic complexity, but they are blind to the *behavioral fossils* that code leaves behind. Ichnite classifies traces into ichnotaxa, zones modules into ichnofacies, reconstructs gait and herd behavior from failure trackways, measures how much developers homogenize architectural strata, corrects for trace-preservation bias, and profiles the depth distribution of behavioral activity across the codebase’s temporal sediment column.

### Core Concepts

1. **Ichnofacies Zonation** — Assigns modules to facies (Skolithos, Cruziana, Zoophycos, Nereites) based on churn, error density, and morphotype diversity.
2. **Ichnotaxonomy** — Classifies log traces by behavioral morphology rather than exception class.
3. **Trackway Analysis** — Models flaky-test pass/fail sequences as locomotion trackways, detecting gait periodicity, limping, herd behavior, and pack-hunting cascades.
4. **Bioturbation Index** — Measures how cross-layer commits homogenize architectural strata (ichnofabric index 1–5).
5. **Taphonomic Grade** — Compares expected trace yield to observed yield, grading preservation quality A–F.
6. **Tiering Profiles** — Maps trace activity across temporal depth zones (surface, shallow, deep, abyssal) and interprets ecological state.

## Installation

```bash
pip install -e .
```

Ichnite requires only the Python standard library (Python 3.9+).

## Usage

### CLI

```bash
# Ichnofacies zonation of modules
ichnite facies ./src --logs ./logs --git ./git_log.json

# Census of ichnotaxa in logs
ichnite taxonomy ./logs

# Trackway analysis for a flaky test
ichnite trackway --history P,F,P,P,F,P,F

# Detect herd behavior across tests
ichnite herd --ci-history ci_runs.json

# Compute bioturbation index per file
ichnite bioturbation --git ./git_log.json --layers ./src

# Grade trace preservation A-F
ichnite taphonomy --logs ./logs --src ./src

# Find ghost trace references
ichnite ghosts --logs ./logs --tickets tickets.txt

# Build stratigraphic tiering profiles
ichnite tiering --git ./git_log.json --logs ./logs

# Full paleoichnological report
ichnite report --src ./src --logs ./logs --git ./git_log.json
```

All commands support `--format json` for machine-readable output.

### Programmatic API

```python
from ichnite.facies import extract_trace_assemblage, ichnofacies_zonation
from ichnite.trackway import trackway_gait, herd_correlation
from ichnite.tiering import tiering_profile, ecological_interpretation

# Facies zonation
metrics = extract_trace_assemblage(root, log_dir, git_log)
facies = ichnofacies_zonation(metrics)

# Trackway analysis
gait = trackway_gait([True, False, True, False, True, False])
print(gait.gait_periodicity)

# Tiering profile
profile = tiering_profile(traces)
print(ecological_interpretation(profile))
```

## Architecture

```
src/ichnite/
  __init__.py       Package metadata
  __main__.py       python -m ichnite entry point
  cli.py            argparse-based CLI
  facies.py         Ichnofacies zonation and trace assemblages
  taxonomy.py       Ichnotaxonomy classification of log morphotypes
  trackway.py       Trackway gait, herd, and pack-hunting analysis
  bioturbation.py   Bioturbation index from git history
  taphonomy.py      Taphonomic grade and ghost-trace detection
  tiering.py        Stratigraphic tiering profiles
  report.py         Full report generation
```

Each module is self-contained and uses only the Python standard library. All domain concepts are documented with inline paleontological references.

## References

- Droser, M.L. & Bottjer, D.J. (1986). A semiquantitative field classification of ichnofabric.
- Seilacher, A. (1967). Bathymetry of trace fossils.
