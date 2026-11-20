# create_admin.py
from app.database import SessionLocal, Base, engine
from app.models import User, Role
from app.security import hash_password

Base.metadata.create_all(bind=engine)
db = SessionLocal()
if not db.query(User).filter(User.email == "admin@example.com").first():
    db.add(User(email="admin@example.com", password_hash=hash_password("Admin@12345"),
                full_name="Super Admin", role=Role.admin))
    db.commit()
    print("Admin created")