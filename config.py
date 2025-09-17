import os

class Config:
    DB_USER = os.getenv("DB_USER", "flask_user")
    DB_PASS = os.getenv("DB_PASS", "secret_password")
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.getenv("DB_NAME", "myapp_db")
    print("DB_USER from env:", os.getenv("DB_USER"))

    SQLALCHEMY_DATABASE_URI = (
        f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
