from fastapi import APIRouter, Depends, HTTPException, status 
from fastapi.security import OAuth2PasswordRequestForm 
from sqlalchemy.orm import Session 
from database import get_db 
from models import User 
from core.security import verify_password, create_access_token 
 
router = APIRouter(prefix="/auth", tags=["auth"]) 
 
@router.post("/login") 
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)): 
    user = db.query(User).filter(User.username == form_data.username).first() 
    if not user or not verify_password(form_data.password, user.hashed_password): 
        raise HTTPException(status_code=401, detail="Invalid username or password") 
    if not user.is_active: 
        raise HTTPException(status_code=403, detail="Account deactivated") 
    token = create_access_token(data={"sub": user.username, "role": user.role}) 
    return { 
        "access_token": token, 
        "token_type": "bearer", 
        "user": {"id": user.id, "username": user.username, "email": user.email, "role": user.role} 
    } 
