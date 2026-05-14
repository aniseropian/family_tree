from app import db
from sqlalchemy import ForeignKey, Column, Integer, String, Date, Boolean, Enum as SQLEnum
from sqlalchemy.orm import relationship
import enum


class Gender(enum.Enum):
    MALE = 'male'
    FEMALE = 'female'
    OTHER = 'other'


class Person(db.Model):
    __tablename__ = 'persons'  # ← МНОЖЕСТВЕННОЕ

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)  # ← users.id
    full_name = Column(String(200), nullable=False)
    birth_date = Column(Date)
    death_date = Column(Date)
    gender = Column(SQLEnum(Gender), default=Gender.MALE)
    is_root = Column(Boolean, default=False)
    pos_x = Column(Integer, default=100)
    pos_y = Column(Integer, default=100)
    photo_url = Column(String(500))
    bio = Column(String(1000))