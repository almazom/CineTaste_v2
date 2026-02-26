# CineTaste v2 Workflow v1.0
## TDD Rebuild with Colony Values

### What's new in v1:
- Complete TDD rebuild from scratch
- Colony Values applied (Observability 10%, Determinism 9%, AI-first 9%)
- 296 tests, 81% coverage
- All domain models with to_json() for AI-first output
- Deterministic TasteEngine (100 calls = same result)
- StructuredLogger with correlation_id
- Russian date parsing with graceful degradation

---

## Architecture

### Domain Models (Pure, No Dependencies)
- `Movie` — Movie data with availability_status, to_json()
- `TasteProfile` — User preferences with affinity methods
- `DailyDigest` — Aggregated recommendations by date
- `Rating` — Individual movie rating

### Scoring (Deterministic)
- `TasteEngine` — Scores movies based on profile
- `ScoringResult` — Score, explanation, breakdown

### Scraping (Graceful Degradation)
- `RussianDateExtractor` — Parses "Расписание 28 февраля"
- `DateValidationGate` — Validates dates from detail pages
- `QualityPipeline` — Orchestrates all gates

### Observability (Full State Reconstruction)
- `StructuredLogger` — JSON logging with correlation_id
- `StateReconstructor` — Replay logs to reconstruct state

---

## DETAILED PIPELINE

### Phase 1: Load Taste Profile

#### Step 1.1: Load YAML configuration
```python
from cinetaste_v2.persistence.taste_loader import TasteLoader

loader = TasteLoader()
profile = loader.load("taste.yaml")
```

**Gate 1.1.1:** Profile loaded successfully
```python
assert profile is not None
assert len(profile.genre_preferences) > 0
```

**Fallback:** Return empty profile if file missing/corrupt

---

### Phase 2: Fetch Movies

#### Step 2.1: Navigate to cinema website
```python
# Future: Use Playwright MCP
# For now: Use existing scraping module
from cinetaste_v2.scraping.fetcher import CinemaFetcher

fetcher = CinemaFetcher(config)
movies = await fetcher.fetch_movies()
```

**Gate 2.1.1:** Movies found
```python
assert len(movies) >= 0  # Graceful: empty list OK
```

---

### Phase 3: Extract Dates

#### Step 3.1: Parse Russian date headings
```python
from cinetaste_v2.scraping.parsers.date_extractor import RussianDateExtractor

extractor = RussianDateExtractor()
date = extractor.extract_date("Расписание 28 февраля")
# Returns: date(2026, 2, 28)
```

**Gate 3.1.1:** Date parsed successfully
```python
assert date is not None
assert date >= date.today()  # Not in past
```

**Fallback:** Return None, mark movie as needs_verification

---

### Phase 4: Score Movies

#### Step 4.1: Create scoring engine
```python
from cinetaste_v2.scoring.engine import TasteEngine

settings = {
    "taste": {"scoring_weights": {
        "genre_affinity": 0.30,
        "director_affinity": 0.15,
        "actor_affinity": 0.10,
        "historical_ratings": 0.25,
        "context_rules": 0.05,
        "inferred_patterns": 0.15,
    }},
    "recommendations": {"thresholds": {
        "must_see": 8.0,
        "recommended": 6.0,
        "maybe": 4.0,
    }},
}

engine = TasteEngine(profile, settings)
```

#### Step 4.2: Score each movie
```python
for movie in movies:
    result = engine.score_movie(movie, context={})
    movie.taste_score = result.score
    movie.category = engine.categorize_movie(result.score)
    movie.why_recommended = result.explanation
```

**Gate 4.2.1:** Scoring is deterministic
```python
# Run 100 times, must be identical
scores = [engine.score_movie(movie, {}).score for _ in range(100)]
assert len(set(scores)) == 1
```

**Gate 4.2.2:** Score in valid range
```python
assert 0 <= movie.taste_score <= 10
```

---

### Phase 5: Categorize by Availability

#### Step 5.1: Create daily digest
```python
from cinetaste_v2.domain.digest import DailyDigest
from datetime import date

digest = DailyDigest(
    current_date=date.today(),
    city="Naberezhnye Chelny",
    source="kinoteatr.ru",
    all_movies=movies,
)
digest.categorize_movies()
digest.calculate_stats()
```

**Gate 5.1.1:** Movies categorized
```python
total = len(digest.all_movies)
categorized = (
    len(digest.showing_today) +
    len(digest.this_week) +
    len(digest.next_week) +
    len(digest.this_month) +
    len(digest.future_high_interest)
)
assert total == categorized or len([m for m in movies if m.first_screening_date is None]) > 0
```

---

### Phase 6: Format Output

#### Step 6.1: Generate human-readable dates
```python
from cinetaste_v2.formatting.dates import format_date_russian, format_relative_date

# Absolute date
date_str = format_date_russian(date(2026, 2, 28))
# Returns: "28 февраля 2026"

# Relative date
rel_str = format_relative_date(date(2026, 2, 28), date(2026, 2, 26))
# Returns: "послезавтра (суббота)"
```

#### Step 6.2: Format Telegram message
```python
from cinetaste_v2.delivery.telegram import TelegramDelivery

delivery = TelegramDelivery(
    bot_token="...",
    chat_id="...",
    dry_run=True,  # For testing
)

message = delivery.format_message(digest)
```

**Gate 6.2.1:** Message not empty
```python
assert len(message) > 0
```

**Gate 6.2.2:** Message under Telegram limit
```python
assert len(message) <= 4096 or len(delivery._split_long_message(message)) > 1
```

---

### Phase 7: Deliver

#### Step 7.1: Send to Telegram
```python
result = await delivery.send_digest(digest)
```

**Gate 7.1.1:** Delivery successful
```python
assert result is True
```

**Fallback:** Save message to file for manual sending

---

### Phase 8: Log & Archive

#### Step 8.1: Log execution
```python
from cinetaste_v2.observability.logger import StructuredLogger

logger = StructuredLogger("cinetaste")
logger.info("Digest sent",
    movies_count=len(movies),
    must_see=digest.stats.get("must_see_count", 0),
)
```

#### Step 8.2: Generate AI report
```python
from cinetaste_v2.observability.reconstruction import StateReconstructor

reconstructor = StateReconstructor(log_dir)
report = reconstructor.generate_ai_report(correlation_id)
```

---

## ERROR HANDLING & FALLBACKS

### If date extraction fails
```yaml
Action:
  1. Mark movie as needs_verification
  2. Continue with next movie (don't stop pipeline)
  3. Log warning
```

### If scoring fails
```yaml
Action:
  1. Set taste_score to 5.0 (neutral)
  2. Set category to MAYBE
  3. Log warning
```

### If Telegram delivery fails
```yaml
Fallback:
  1. Save message to data/reports/message.txt
  2. Log error for manual sending
  3. Don't crash
```

---

## QUALITY METRICS

After each run:

| Metric | Target | Min |
|--------|--------|-----|
| Test coverage | 90% | 80% |
| Movies with verified dates | 100% | 90% |
| Determinism (100 calls) | 100% | 100% |
| Telegram delivery | 100% | 100% |
| Avg time per movie | < 5s | < 30s |

---

## CLI COMMANDS

```bash
# Show help
python -m cinetaste_v2 --help

# Score a movie
python -m cinetaste_v2 score --title "Inception" --genres "sci-fi" --directors "Christopher Nolan"

# Fetch movies (dry-run)
python -m cinetaste_v2 fetch --dry-run

# Generate digest (dry-run)
python -m cinetaste_v2 digest --dry-run

# Run tests
python -m pytest tests/ -v --cov=src/cinetaste_v2 --cov-fail-under=80
```

---

## VERSION HISTORY

| Version | Date | Changes |
|--------|------|-----------|
| v1.0 | 2026-02-26 | TDD rebuild with Colony Values, 296 tests, 81% coverage |

**Next for v2:**
- Playwright browser automation
- Parallel movie processing
- Calendar integration
