from sqlalchemy import String, Integer, Boolean, CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from db import Base

class Institution(Base):
    __tablename__ = "institution"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), default="")
    code: Mapped[str] = mapped_column(String(30), default="")
    locality: Mapped[str] = mapped_column(String(120), default="")
    province: Mapped[str] = mapped_column(String(120), default="")
    contact_email: Mapped[str] = mapped_column(String(254), default="")
    __table_args__ = (CheckConstraint("id = 1", name="single_institution"),)

class AcademicYear(Base):
    __tablename__ = "academic_years"
    id: Mapped[int] = mapped_column(primary_key=True)
    start_year: Mapped[int] = mapped_column(Integer, unique=True)
    active: Mapped[bool] = mapped_column(Boolean, default=False)
    __table_args__ = (CheckConstraint("start_year BETWEEN 2000 AND 2200", name="valid_year"),)

class Subject(Base):
    __tablename__ = "subjects"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(24), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    language: Mapped[str | None] = mapped_column(String(35), nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)

class TrainingGroup(Base):
    __tablename__ = "training_groups"
    id: Mapped[int] = mapped_column(primary_key=True)
    year_id: Mapped[int] = mapped_column(ForeignKey("academic_years.id"))
    name: Mapped[str] = mapped_column(String(100))
    capacity: Mapped[int] = mapped_column(Integer, default=33)
    __table_args__ = (CheckConstraint("capacity BETWEEN 1 AND 33", name="valid_capacity"),
                      UniqueConstraint("year_id", "name", name="unique_group_year"))
