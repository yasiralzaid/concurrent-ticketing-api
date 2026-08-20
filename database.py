import os
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base

# load credentials from .env file
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

# create async engine
engine = create_async_engine(DATABASE_URL, echo=True)

# create session factory for database transactions
async_session_maker = async_sessionmaker(
    engine, 
    class_=AsyncSession, 
    expire_on_commit=False
)

# base class for future database models
Base = declarative_base()

# dependency function to inject database sessions
async def get_db():
    async with async_session_maker() as session:
        yield session