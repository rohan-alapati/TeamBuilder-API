from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Type(Base):
    __tablename__ = "types"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(unique=True, index=True)
