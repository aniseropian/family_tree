from app import db
from sqlalchemy import ForeignKey, Column, Integer, DateTime, Enum as SQLEnum
from sqlalchemy.orm import relationship
import enum


class RelationshipType(enum.Enum):
    FATHER = 'father'
    MOTHER = 'mother'
    SPOUSE = 'spouse'
    CHILD = 'child'
    SIBLING = 'sibling'
    GRANDFATHER = 'grandfather'
    GRANDMOTHER = 'grandmother'


class Relationship(db.Model):
    __tablename__ = 'relationships'  # ← МНОЖЕСТВЕННОЕ

    id = Column(Integer, primary_key=True)
    from_person_id = Column(Integer, ForeignKey('persons.id'), nullable=False)  # ← persons.id
    to_person_id = Column(Integer, ForeignKey('persons.id'), nullable=False)  # ← persons.id
    relationship_type = Column(SQLEnum(RelationshipType), nullable=False)
    created_at = Column(DateTime, default=db.func.now())

    from_person = relationship('Person', foreign_keys=[from_person_id], backref='relationships_from')
    to_person = relationship('Person', foreign_keys=[to_person_id], backref='relationships_to')