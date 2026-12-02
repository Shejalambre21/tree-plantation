"""python -m scripts.create_officer you@nmmc.gov.in "Name" 9876543210 'Password123' [ADMIN]"""
import sys
from app.database import SessionLocal
from app.models import User
from app.security import hash_password

email, name, phone, pwd = sys.argv[1:5]
role = sys.argv[5] if len(sys.argv) > 5 else "OFFICER"
with SessionLocal() as db:
    db.add(User(email=email.lower(), name=name, phone=phone, password_hash=hash_password(pwd), role=role))
    db.commit()
print("created", role, email)
