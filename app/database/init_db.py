from app.database.base import Base
from app.database.session import engine

from app.models.user import User

def init_db():
    print("Creating database tables...")

    Base.metadata.create_all(bind=engine)

    print("Database initialized successfully!")