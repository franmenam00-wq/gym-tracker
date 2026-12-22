import json
from pathlib import Path
from sqlalchemy import text
from database import engine

data = json.loads(
    Path("data/repdb/free.es.json").read_text(encoding="utf-8")
)

sql = text("""
INSERT INTO exercises (slug, name, body_part, equipment, primary_muscles,
                       description, instructions, image_start, image_peak,
                       category, difficulty)
VALUES (:slug, :name, :body_part, :equipment, :muscles,
        :description, :instructions, :image_start, :image_peak,
        :category, :difficulty)
ON DUPLICATE KEY UPDATE
  name = VALUES(name), body_part = VALUES(body_part),
  equipment = VALUES(equipment), primary_muscles = VALUES(primary_muscles),
  description = VALUES(description), instructions = VALUES(instructions),
  image_start = VALUES(image_start), image_peak = VALUES(image_peak),
  category = VALUES(category), difficulty = VALUES(difficulty)
""")

def image_path(ex_id, variants, wanted):
    if wanted in variants:
        return f"images/flat/{ex_id}-{wanted}.webp"
    if "main" in variants:
        return f"images/flat/{ex_id}-main.webp"
    return None

with engine.begin() as conn:
    for ex in data["exercises"]:
        variants = ex.get("images", {}).get("flat", [])
        conn.execute(sql, {
            "slug": ex["id"],
            "name": ex["name"],
            "body_part": ex.get("body_part"),
            "equipment": ex.get("equipment", "bodyweight"),
            "muscles": ", ".join(ex.get("primary_muscles", [])),
            "description": ex.get("description"),
            "instructions": "\n".join(ex.get("instructions", [])),
            "image_start": image_path(ex["id"], variants, "start"),
            "image_peak": image_path(ex["id"], variants, "peak"),
            "category": ex.get("category"),
            "difficulty": ex.get("difficulty"),
        })

print(f"Importados {len(data['exercises'])} ejercicios")