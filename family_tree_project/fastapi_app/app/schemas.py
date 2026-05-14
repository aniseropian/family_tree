from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import date, datetime


class UserBase(BaseModel):
    user_name: str
    email: EmailStr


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
    birth_date: Optional[date] = None
    gender: Optional[str] = "other"
    position_x: Optional[int] = 0
    position_y: Optional[int] = 0


class PersonCreate(PersonBase):
    user_id: int
    father_id: Optional[int] = None
    mother_id: Optional[int] = None


class PersonResponse(PersonBase):
    id: int
    user_id: int
    father_id: Optional[int]
    mother_id: Optional[int]

    class Config:
        from_attributes = True


class TreeData(BaseModel):
    nodes: List[PersonResponse]
    edges: List[dict]


class HashRequest(BaseModel):
    text: str


class HashResponse(BaseModel):
    request: str
    result: str


class InviteCreate(BaseModel):
    email: EmailStr
    relationship_type: str
    target_person_id: Optional[int] = None


class InviteResponse(BaseModel):
    invite_link: str
    token: str