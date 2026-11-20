import re
from app.database import SessionLocal, Base, engine
from app.models import Category

DEFAULTS = [
    "Lofi", "Sad", "Romantic", "Happy", "Chill", "Energetic", "Motivational",
    "Party", "Devotional", "Rap", "Hip-Hop", "Pop", "EDM", "Rock",
    "Classical", "Bollywood", "Punjabi", "Instrumental",
    "Workout", "Study", "Sleep", "Travel",
]

def slugify(n): return re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-")

Base.metadata.create_all(bind=engine)
db = SessionLocal()
added = 0
for name in DEFAULTS:
    if not db.query(Category).filter(Category.slug == slugify(name)).first():
        db.add(Category(name=name, slug=slugify(name)))
        added += 1
db.commit()
print(f"{added} categories added")