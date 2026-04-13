import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from dotenv import load_dotenv

load_dotenv()  # Reads the .env file and loads values into environment variables

SERVER = os.getenv('DB_SERVER')
DATABASE = os.getenv('DB_NAME')
DRIVER = os.getenv('DB_DRIVER')

CONN_STRING = f'mssql+pyodbc://{SERVER}/{DATABASE}?driver={DRIVER}&trusted_connection=yes'

engine = create_engine(CONN_STRING, fast_executemany=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass

def get_db():
    """
    Dependency function that provides a database session.
    FastAPI calls this automatically before each endpoint that needs the database.
    The try/finally ensures the session is always closed, even if an error occurs.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()