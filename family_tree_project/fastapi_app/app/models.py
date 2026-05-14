from sqlalchemy import Column, Integer, String, Date, DateTime, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True, index=True)
    user_name = Column(String(64), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False, index=True)
    password_hash = Column(String(128), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    persons = relationship("Person", back_populates="owner", foreign_keys="Person.user_id")


class Person(Base):
    __tablename__ = "persons"
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String(64), nullable=False)
    last_name = Column(String(64), nullable=False)
    middle_name = Column(String(64), nullable=True)
    birth_date = Column(Date, nullable=True)
    death_date = Column(Date, nullable=True)
    birth_place = Column(String(255), nullable=True)
    death_place = Column(String(255), nullable=True)
    gender = Column(String(10), default="other")
    biography = Column(Text, nullable=True)
    photo_url = Column(String(255), nullable=True)
    position_x = Column(Integer, default=0)
    position_y = Column(Integer, default=0)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    family_id = Column(Integer, ForeignKey("families.id"), nullable=True)

    owner = relationship("User", back_populates="persons", foreign_keys=[user_id])
    family = relationship("Family", back_populates="children", foreign_keys=[family_id])


class Family(Base):
    __tablename__ = "families"
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True, index=True)
    father_id = Column(Integer, ForeignKey("persons.id"), nullable=True)
    mother_id = Column(Integer, ForeignKey("persons.id"), nullable=True)
    marriage_date = Column(Date, nullable=True)
    marriage_place = Column(String(255), nullable=True)
    divorce_date = Column(Date, nullable=True)

    father = relationship("Person", foreign_keys=[father_id])
    mother = relationship("Person", foreign_keys=[mother_id])
    children = relationship("Person", back_populates="family", foreign_keys="Person.family_id")