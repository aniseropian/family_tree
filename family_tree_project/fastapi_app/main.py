from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import date, datetime
from sqlalchemy.orm import Session
import hashlib

from app.database import SessionLocal, Base, engine
from app.models import User, Person, Family

# Создаём таблицы в БД (ОДИН РАЗ!)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Family Tree API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5000", "http://localhost:5000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== PYDANTIC SCHEMES ====================

class UserBase(BaseModel):
    user_name: str
    email: str


class UserCreate(UserBase):
    password: str


class UserResponse(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class PersonBase(BaseModel):
    first_name: str
    last_name: str
    middle_name: Optional[str] = None
    birth_date: Optional[date] = None
    death_date: Optional[date] = None
    birth_place: Optional[str] = None
    death_place: Optional[str] = None
    gender: str = "other"
    biography: Optional[str] = None
    photo_url: Optional[str] = None
    position_x: int = 0
    position_y: int = 0


class PersonCreate(PersonBase):
    user_id: int
    family_id: Optional[int] = None
    father_id: Optional[int] = None
    mother_id: Optional[int] = None
    relationship: Optional[str] = None


class PersonResponse(PersonBase):
    id: int
    user_id: int
    family_id: Optional[int]

    class Config:
        from_attributes = True


class FamilyBase(BaseModel):
    father_id: Optional[int] = None
    mother_id: Optional[int] = None
    marriage_date: Optional[date] = None
    marriage_place: Optional[str] = None


class FamilyResponse(FamilyBase):
    id: int

    class Config:
        from_attributes = True


class HashResponse(BaseModel):
    request: str
    result: str


class LoginResponse(BaseModel):
    message: str
    user_id: int
    user_name: str


# ==================== HELPER FUNCTIONS ====================

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


# ==================== ROOT & HEALTH ====================

@app.get("/")
def root():
    return {"message": "Family Tree API is running"}


@app.get("/health")
def health_check():
    return {"status": "ok"}


# ==================== API ENDPOINTS ====================

@app.get("/api/hash/{text}", response_model=HashResponse)
def get_hash(text: str):
    return HashResponse(
        request=text,
        result=hashlib.sha256(text.encode()).hexdigest()
    )


# ==================== AUTH ENDPOINTS ====================

@app.post("/auth/register", response_model=UserResponse, status_code=201)
def register(user: UserCreate):
    db = SessionLocal()
    try:
        existing = db.query(User).filter(
            (User.user_name == user.user_name) | (User.email == user.email)
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail="User already exists")

        db_user = User(
            user_name=user.user_name,
            email=user.email,
            password_hash=hash_password(user.password)
        )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return db_user
    finally:
        db.close()


@app.post("/auth/login", response_model=LoginResponse)
def login(user_name: str, password: str):
    db = SessionLocal()
    try:
        db_user = db.query(User).filter(User.user_name == user_name).first()
        if not db_user or db_user.password_hash != hash_password(password):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        return LoginResponse(
            message="Login successful",
            user_id=db_user.id,
            user_name=db_user.user_name
        )
    finally:
        db.close()


# ==================== TREE ENDPOINTS ====================

@app.get("/tree/{user_id}")
def get_tree(user_id: int):
    db = SessionLocal()
    try:
        persons = db.query(Person).filter(Person.user_id == user_id).all()
        nodes = []
        edges = []
        for person in persons:
            nodes.append({
                "id": person.id,
                "first_name": person.first_name,
                "last_name": person.last_name,
                "middle_name": person.middle_name,
                "birth_date": person.birth_date.isoformat() if person.birth_date else None,
                "death_date": person.death_date.isoformat() if person.death_date else None,
                "gender": person.gender,
                "position_x": person.position_x,
                "position_y": person.position_y,
                "family_id": person.family_id
            })
            if person.family:
                if person.family.father_id:
                    edges.append({"source": person.family.father_id, "target": person.id, "type": "parent-child"})
                if person.family.mother_id:
                    edges.append({"source": person.family.mother_id, "target": person.id, "type": "parent-child"})
        return {"nodes": nodes, "edges": edges}
    finally:
        db.close()


@app.post("/tree/person", response_model=PersonResponse)
def add_person(person: PersonCreate):
    db = SessionLocal()
    try:
        if person.relationship in ['sibling', 'child'] and (person.father_id or person.mother_id):
            family = db.query(Family).filter(
                Family.father_id == person.father_id,
                Family.mother_id == person.mother_id
            ).first()
            if not family:
                family = Family(father_id=person.father_id, mother_id=person.mother_id)
                db.add(family)
                db.commit()
                db.refresh(family)
            db_person = Person(
                first_name=person.first_name, last_name=person.last_name,
                middle_name=person.middle_name, birth_date=person.birth_date,
                death_date=person.death_date, birth_place=person.birth_place,
                death_place=person.death_place, gender=person.gender,
                biography=person.biography, photo_url=person.photo_url,
                user_id=person.user_id, family_id=family.id,
                position_x=person.position_x, position_y=person.position_y
            )
        else:
            db_person = Person(
                first_name=person.first_name, last_name=person.last_name,
                middle_name=person.middle_name, birth_date=person.birth_date,
                death_date=person.death_date, birth_place=person.birth_place,
                death_place=person.death_place, gender=person.gender,
                biography=person.biography, photo_url=person.photo_url,
                user_id=person.user_id, family_id=person.family_id,
                position_x=person.position_x, position_y=person.position_y
            )
        db.add(db_person)
        db.commit()
        db.refresh(db_person)
        return db_person
    finally:
        db.close()


@app.put("/tree/person/{person_id}/position")
def update_position(person_id: int, position_x: int, position_y: int):
    db = SessionLocal()
    try:
        person = db.query(Person).filter(Person.id == person_id).first()
        if not person:
            raise HTTPException(status_code=404, detail="Person not found")
        person.position_x = position_x
        person.position_y = position_y
        db.commit()
        return {"success": True, "message": "Position updated"}
    finally:
        db.close()


# ==================== PERSON ENDPOINTS ====================

@app.get("/person/{person_id}")
def get_person_full(person_id: int):
    db = SessionLocal()
    try:
        person = db.query(Person).filter(Person.id == person_id).first()
        if not person:
            raise HTTPException(status_code=404, detail="Person not found")
        parents = []
        if person.family:
            if person.family.father: parents.append(person.family.father)
            if person.family.mother: parents.append(person.family.mother)
        siblings = [p for p in person.family.children if p.id != person_id] if person.family else []
        families_where_parent = db.query(Family).filter(
            (Family.father_id == person_id) | (Family.mother_id == person_id)
        ).all()
        children = []
        for family in families_where_parent:
            children.extend(family.children)
        return {"person": person, "parents": parents, "siblings": siblings, "children": children}
    finally:
        db.close()


@app.put("/person/{person_id}")
def update_person(person_id: int, person_data: PersonCreate):
    db = SessionLocal()
    try:
        person = db.query(Person).filter(Person.id == person_id).first()
        if not person:
            raise HTTPException(status_code=404, detail="Person not found")
        for field, value in person_data.model_dump(exclude_unset=True).items():
            if hasattr(person, field):
                setattr(person, field, value)
        db.commit()
        db.refresh(person)
        return person
    finally:
        db.close()


@app.delete("/person/{person_id}")
def delete_person(person_id: int):
    db = SessionLocal()
    try:
        person = db.query(Person).filter(Person.id == person_id).first()
        if not person:
            raise HTTPException(status_code=404, detail="Person not found")
        db.delete(person)
        db.commit()
        return {"success": True, "message": "Person deleted"}
    finally:
        db.close()


# ==================== FAMILY ENDPOINTS ====================

@app.post("/family", response_model=FamilyResponse)
def create_family(family: FamilyBase):
    db = SessionLocal()
    try:
        db_family = Family(**family.model_dump())
        db.add(db_family)
        db.commit()
        db.refresh(db_family)
        return db_family
    finally:
        db.close()


@app.get("/family/{family_id}", response_model=FamilyResponse)
def get_family(family_id: int):
    db = SessionLocal()
    try:
        family = db.query(Family).filter(Family.id == family_id).first()
        if not family:
            raise HTTPException(status_code=404, detail="Family not found")
        return family
    finally:
        db.close()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)