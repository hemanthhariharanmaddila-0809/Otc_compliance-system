import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    rbi_api_url: str = "http://rbi-server:5000"
    shared_data_dir: str = "/shared-data"
    bank_port: int = 8002
    debug: bool = False
    secret_key: str = "change-this-in-production"

    class Config:
        env_file = ".env"

settings = Settings()
