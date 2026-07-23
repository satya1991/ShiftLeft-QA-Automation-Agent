from app.database.base import Base
from app.database.session import engine
from app.models.user import User
from app.models.story import Story
from app.models.workflow import Workflow


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    print("All tables created successfully.")


if __name__ == "__main__":
    init_db()
