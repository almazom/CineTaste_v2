#!/usr/bin/env python3
"""Run CineTaste for Каро Фильм"""
import sys
sys.path.insert(0, 'src')

from datetime import date
from cinetaste_v2.persistence.taste_loader import TasteLoader
from cinetaste_v2.domain.movie import Movie
from cinetaste_v2.scoring.engine import TasteEngine
from cinetaste_v2.message_templates import TemplateEngine
import subprocess

print("🎬 CineTaste - Каро Фильм")
print("-" * 40)

profile = TasteLoader().load("taste.yaml")

movies = [
    Movie(id="1", title="Убийство священного оленя", genres=["european_indie", "thriller"],
          directors=["Йоргос Лантимос"], actors=["Николь Кидман"], year=2017, first_screening_date=date(2026, 3, 8)),
]

settings = {
    "taste": {"scoring_weights": {
        "genre_affinity": 0.30, "director_affinity": 0.15, "actor_affinity": 0.10,
        "historical_ratings": 0.25, "context_rules": 0.05, "inferred_patterns": 0.15,
    }},
    "recommendations": {"thresholds": {"must_see": 8.0, "recommended": 6.0, "maybe": 4.0}},
}

engine = TasteEngine(profile, settings)
for m in movies:
    r = engine.score_movie(m, {})
    m.taste_score = r.score
    m.category = engine.categorize_movie(r.score)

movies_dict = [{
    "title": m.title,
    "directors": m.directors,
    "taste_score": m.taste_score,
    "first_screening_date": m.first_screening_date,
    "showtimes": [{"time": "19:30"}],
} for m in movies]

template = TemplateEngine.get("standard", cinema_name="Каро Фильм")
message = template.render(movies_dict, reference_date=date.today())
result = subprocess.run(["t2me", "send", message], capture_output=True, text=True)

if result.returncode == 0:
    print("✅ Sent to Telegram!")
else:
    print("❌ Failed:", result.stderr)
