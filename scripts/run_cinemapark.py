#!/usr/bin/env python3
"""Run CineTaste for Синемапарк"""
import sys
sys.path.insert(0, 'src')

from datetime import date
from cinetaste_v2.persistence.taste_loader import TasteLoader
from cinetaste_v2.domain.movie import Movie
from cinetaste_v2.scoring.engine import TasteEngine
from cinetaste_v2.message_templates import TemplateEngine
import subprocess

print("🎬 CineTaste - Синемапарк")
print("-" * 40)

profile = TasteLoader().load("taste.yaml")

movies = [
    Movie(id="1", title="Апокалипсис сегодня", genres=["war_drama", "classic"],
          directors=["Франсис Форд Коппола"], year=1979, first_screening_date=date(2026, 2, 28)),
    Movie(id="2", title="Андрей Рублев", genres=["art_house", "classic"],
          directors=["Андрей Тарковский"], year=1966, first_screening_date=date(2026, 3, 5)),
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
    "showtimes": [{"time": "18:00"}, {"time": "20:30"}],
} for m in movies]

message = TemplateEngine.render("standard", movies_dict, reference_date=date.today())
result = subprocess.run(["t2me", "send", message], capture_output=True, text=True)

if result.returncode == 0:
    print("✅ Sent to Telegram!")
else:
    print("❌ Failed:", result.stderr)
