from pydantic import BaseModel
import os


class Settings(BaseModel):
    app_name: str = "AI Voice Navigation"
    environment: str = os.getenv("ENVIRONMENT", "development")
    debug: bool = environment != "production"


settings = Settings()


