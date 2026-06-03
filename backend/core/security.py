from passlib.context import CryptContext 
from jose import jwt 
from datetime import datetime, timedelta 
from core.config import settings 
 
pwd_context = CryptContext( 
    schemes=["bcrypt"], 
    deprecated="auto", 
    bcrypt__rounds=12 
) 
 
def verify_password(plain_password: str, hashed_password: str) -> bool: 
    try: 
        result = pwd_context.verify(plain_password, hashed_password) 
        print(f"Password verify result: {result}") 
        return result 
    except Exception as e: 
        print(f"Password verify error: {str(e)}") 
        return False 
 
def get_password_hash(password: str) -> str: 
    return pwd_context.hash(password) 
 
def create_access_token(data: dict, expires_delta: timedelta = None): 
    to_encode = data.copy() 
    expire = datetime.utcnow() + ( 
        expires_delta or timedelta(minutes=480) 
    ) 
    to_encode.update({"exp": expire}) 
    return jwt.encode( 
        to_encode, 
        settings.SECRET_KEY, 
        algorithm=settings.ALGORITHM 
    ) 

def create_refresh_token(data: dict) -> str:
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS or 7)
    to_encode = data.copy()
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt
