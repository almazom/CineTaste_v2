# CineTaste v2 Flows System
## Versioned workflow documentation for cinema recommendation pipeline

### Concept
Each version is a complete, self-contained set of instructions for collecting, filtering, and sending recommendations. The workflow describes:
- Which modules to use
- In what order
- What quality gates to verify
- What to do on errors

### Structure

```
flows/
├── README.md           # This file
├── latest → v1/        # Symlink to current version (always up to date!)
├── v1/
│   └── FLOW.md         # Version 1.0 — TDD rebuild with Colony Values
└── archive/            # Archive of old versions
```

### Versioning Principle

1. **Current version** — always the highest (v1)
2. **Development** — copy current to next, make changes
3. **Testing** — run full pipeline on next
4. **Release** — move next to new version
5. **Archive** — old version goes to archive/

### Workflow Lifecycle

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   v1/FLOW   │ ──▶ │   v2/FLOW   │ ──▶ │   v3/FLOW   │
│   (active)  │     │  (develop)  │     │  (future)   │
└─────────────┘     └─────────────┘     └─────────────┘
       │                   │                   │
       ▼                   ▼                   ▼
  archive/v1         archive/v2          (future)
```

### Quick Access (Latest)

**Always current flow:**
```bash
# Read current version
cat flows/latest/FLOW.md

# Or open in editor
vim flows/latest/FLOW.md
```

**Symlink `latest` always points to the current stable version.**

### Usage

#### Run current version
```bash
cd /home/pets/zoo/CineTaste_v2
source .venv/bin/activate

# Score a movie
python -m cinetaste_v2 score --title "Inception" --genres "sci-fi"

# Fetch movies (dry-run)
python -m cinetaste_v2 fetch --dry-run

# Generate digest (dry-run)
python -m cinetaste_v2 digest --dry-run
```

#### Creating a new version
```bash
# 1. Copy current
mkdir flows/v2
cp flows/v1/FLOW.md flows/v2/FLOW.md

# 2. Edit flows/v2/FLOW.md

# 3. Test
python -m pytest tests/ -v --cov=src/cinetaste_v2

# 4. Release
mv flows/v1 flows/archive/v1_$(date +%Y%m%d)
mv flows/v2 flows/v1

# 5. Update symlink latest (IMPORTANT!)
cd flows && ln -sfn v1 latest && cd ..

# Verify
ls -la flows/latest  # → latest -> v1
```

### FLOW.md Requirements

Each FLOW.md must contain:

1. **Header** — version, date, brief description of changes
2. **Phase breakdown** — logical phases
3. **Step details** — for each step:
   - Module to use
   - Input data
   - Expected output
   - Quality gates
4. **Error handling** — what to do on errors
5. **Metrics** — how to measure quality

### Colony Values Applied

| Value | Weight | Application |
|-------|--------|-------------|
| **Observability** | 10% | Full state reconstruction from logs |
| **Simplicity** | 10% | KISS, minimal abstractions |
| **Determinism** | 9% | Same input = same output, always |
| **AI-first** | 9% | All outputs structured JSON |
| **No smell** | 9% | Linting, docstrings, clean code |
| **Testability** | 7% | Every artifact has test path |

### Modules

| Module | Purpose |
|--------|---------|
| `domain.movie` | Movie data model with to_json() |
| `domain.taste_profile` | User preferences |
| `domain.digest` | Daily digest aggregation |
| `scoring.engine` | Deterministic scoring |
| `scraping.parsers` | Russian date extraction |
| `scraping.quality` | Quality gates |
| `formatting.dates` | Human-readable dates |
| `delivery.telegram` | Notifications |
| `observability.logger` | Structured JSON logging |

### Quality Gates

Each gate is a check that:
- Has a clear condition (pass/fail)
- Has an action on fail
- Is logged

Gate types:
- **CRITICAL** — pipeline stops
- **HIGH** — skip movie, continue
- **WARNING** — log, continue

### Metrics

After each run collect:
- Total movies found
- With verified dates (%)
- With screenshots (%)
- With directors (%)
- Telegram delivery success
- Execution time

### Quick Start

```bash
# 1. Setup
cd /home/pets/zoo/CineTaste_v2
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# 2. Run tests
python -m pytest tests/ -v --cov=src/cinetaste_v2

# 3. Run CLI
python -m cinetaste_v2 --help

# 4. Score a movie
python -m cinetaste_v2 score --title "Test" --genres "drama"
```

### Version History

| Version | Date | Changes |
|--------|------|-----------|
| v1.0 | 2026-02-26 | TDD rebuild with Colony Values, 296 tests, 81% coverage |
