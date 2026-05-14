from app import db
from sqlalchemy import ForeignKey, Column, Integer, String, DateTime
from sqlalchemy.orm import relationship
import uuid


class Invite(db.Model):
    __tablename__ = 'invites'  # ← МНОЖЕСТВЕННОЕ

    id = Column(Integer, primary_key=True)
    sender_id = Column(Integer, ForeignKey('users.id'), nullable=False)  # ← users.id
    recipient_email = Column(String(120), nullable=False)
    relationship_type = Column(String(50), default='spouse')
    target_person_id = Column(Integer, ForeignKey('persons.id'))  # ← persons.id
    token = Column(String(100), default=lambda: str(uuid.uuid4()))
    created_at = Column(DateTime, default=db.func.now())
    accepted = Column(db.Boolean, default=False)

    sender = relationship('User', backref='invites_sent')
    target_person = relationship('Person', backref='invites_received')