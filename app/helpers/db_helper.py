from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from app.configs.config import SQLALCHEMY_DATABASE_URI
from app.models.user_conversation import Base


engine = create_async_engine(SQLALCHEMY_DATABASE_URI, echo=False, future=True)
AsyncSessionLocal = sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
sync_db_url = SQLALCHEMY_DATABASE_URI.replace("mysql+aiomysql://", "mysql+pymysql://")
sync_engine = create_engine(sync_db_url, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=sync_engine)

async def init_models():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_session():
    async with AsyncSessionLocal() as session:
        yield session