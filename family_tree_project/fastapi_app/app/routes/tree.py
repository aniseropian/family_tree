from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from ..models import Person, User
from ..schemas import PersonCreate, PersonResponse, TreeData
import logging

router = APIRouter(prefix="/tree", tags=["Family Tree"])
logger = logging.getLogger(__name__)


@router.get("/{user_id}", response_model=TreeData)
async def get_tree(user_id: int, db: Session = Depends(get_db)):
    logger.info(f"Getting tree for user: {user_id}")

    persons = db.query(Person).filter(Person.user_id == user_id).all()

    nodes = persons
    edges = []

    for person in persons:
        if person.father_id:
            edges.append({
                "source": person.father_id,
                "target": person.id,
                "relationship": "father"
            })
        if person.mother_id:
            edges.append({
                "source": person.mother_id,
                "target": person.id,
                "relationship": "mother"
            })

    return {"nodes": nodes, "edges": edges}


@router.post("/person", response_model=PersonResponse)
async def add_person(person: PersonCreate, db: Session = Depends(get_db)):
    logger.info(f"Adding person: {person.first_name} {person.last_name}")

    db_person = Person(**person.model_dump())
    db.add(db_person)
    db.commit()
    db.refresh(db_person)

    return db_person


@router.put("/person/{person_id}/position")
async def update_position(person_id: int, position_x: int, position_y: int, db: Session = Depends(get_db)):
    logger.info(f"Updating position for person: {person_id}")

    person = db.query(Person).filter(Person.id == person_id).first()
    if not person:
        raise HTTPException(status_code=404, detail="Person not found")

    person.position_x = position_x
    person.position_y = position_y
    db.commit()

    return {"success": True, "message": "Position updated"}