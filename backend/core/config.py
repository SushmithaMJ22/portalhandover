from pydantic_settings import BaseSettings 
from typing import Optional

class Settings(BaseSettings): 
    DATABASE_URL: str = "sqlite:///./handover.db" 
    SECRET_KEY: str = "supersecretkey123changeinproduction" 
    ALGORITHM: str = "HS256" 
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480 
    
    REFRESH_TOKEN_EXPIRE_DAYS: Optional[int] = 7
    S3_BUCKET_NAME: Optional[str] = None
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_REGION: Optional[str] = "us-east-1"
    STORAGE_MODE: Optional[str] = "local"
    UPLOAD_DIR: Optional[str] = "./uploads"

    class Config: 
        env_file = ".env" 
        extra = "allow"
 
settings = Settings() 
