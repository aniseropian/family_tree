from fastapi import APIRouter
import hashlib
from ..schemas import HashRequest, HashResponse
import logging

router = APIRouter(prefix="/api", tags=["API"])
logger = logging.getLogger(__name__)


@router.get("/hash/{text}", response_model=HashResponse)
async def get_hash(text: str):
    logger.info(f"Hashing text: {text}")

    hash_result = hashlib.sha256(text.encode('utf-8')).hexdigest()

    return HashResponse(
        request=text,
        result=hash_result
    )