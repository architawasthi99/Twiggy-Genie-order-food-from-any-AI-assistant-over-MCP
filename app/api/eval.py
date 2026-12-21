from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.schemas.eval import EvalTokenRequest, EvalTokenResponse
from app.services.tokens import create_access_token

router = APIRouter(prefix="/api/eval", tags=["evaluation"])

@router.post("/token", response_model=EvalTokenResponse)
def create_eval_token(payload: EvalTokenRequest, db: Session = Depends(get_db)):
    user = User(
        diet=payload.diet,
        allergens=[a.strip().lower() for a in payload.allergens if a.strip()],
        city=payload.city.strip(),
        default_budget=payload.budget,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return EvalTokenResponse(token=create_access_token(user.id))
