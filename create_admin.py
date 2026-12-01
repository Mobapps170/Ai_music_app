import os, sys
from getpass import getpass
from app.database import SessionLocal, Base, engine
from app.models import User, Role
from app.security import hash_password

Base.metadata.create_all(bind=engine)

email = os.getenv("ADMIN_EMAIL") or input("Admin email: ").strip()
name = os.getenv("ADMIN_NAME") or "Admin"
password = os.getenv("ADMIN_PASSWORD") or getpass("Admin password (min 12 chars): ")

if len(password) < 12:
    sys.exit("Password kam se kam 12 characters ka rakho")

db = SessionLocal()
user = db.query(User).filter(User.email == email).first()
if user:
    user.password_hash = hash_password(password)
    user.role = Role.admin
    user.is_active = True
    print("Existing user updated as admin (password reset)")
else:
    db.add(User(email=email, password_hash=hash_password(password),
                full_name=name, role=Role.admin))
    print("Admin created")
db.commit()
