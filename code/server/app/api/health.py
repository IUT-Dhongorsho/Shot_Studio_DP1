from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class Health(BaseModel):
    status: Literal["ok"]


@router.get("/health")
def health() -> Health:
    """Says that the API process answers. It does not check the database or Redis."""
    return Health(status="ok")
