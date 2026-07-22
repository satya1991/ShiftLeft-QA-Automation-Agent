from datetime import datetime, timezone

from sqlalchemy import DateTime,Float,Integer,String,Text
from sqlalchemy.orm import Mapped,mapped_column

from app.database.base import Base

class Story(Base):
    __tablename__="stories"

    id:Mapped[int]=mapped_column(Integer,primary_key=True,index=True)

    jira_key:Mapped[str]=mapped_column(String(50),unique=True,index=True)

    project:Mapped[str]=mapped_column(String(100))

    summary:Mapped[str]=mapped_column(String(500))

    description:Mapped[str]=mapped_column(Text,nullable=True)

    issue_type: Mapped[str | None] = mapped_column(String(100), nullable=True)

    status: Mapped[str | None] = mapped_column(String(100), nullable=True)

    priority: Mapped[str | None] = mapped_column(String(100), nullable=True)

    reporter: Mapped[str | None] = mapped_column(String(255), nullable=True)

    assignee: Mapped[str | None] = mapped_column(String(255), nullable=True)

    creator: Mapped[str | None] = mapped_column(String(255), nullable=True)

    sprint: Mapped[str | None] = mapped_column(String(255), nullable=True)

    story_points: Mapped[float | None] = mapped_column(Float, nullable=True)

    created: Mapped[datetime | None] = mapped_column(
    DateTime(timezone=True),
    nullable=True
)

    updated: Mapped[datetime | None] = mapped_column(
    DateTime(timezone=True),
    nullable=True
)

    last_synced: Mapped[datetime] = mapped_column(
    DateTime(timezone=True),
    default=lambda: datetime.now(timezone.utc)
    )