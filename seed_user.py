from app.database.session import SessionLocal
from app.models.user import User
from app.core.security import hash_password

db = SessionLocal()

existing = db.query(User).filter(User.email == "admin@shiftleft.qa").first()
if not existing:
    user = User(
        username="admin",
        email="admin@shiftleft.qa",
        password=hash_password("Admin@123"),
        role="ADMIN",
        is_active=True,
    )
    db.add(user)
    db.commit()
    print("Created: admin@shiftleft.qa / Admin@123")
else:
    print("User admin@shiftleft.qa already exists.")

db.close()
