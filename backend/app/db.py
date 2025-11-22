import os
from clickhouse_driver import Client as CHClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

# ClickHouse client (sync)
def get_clickhouse_client():
    host = os.getenv("CLICKHOUSE_HOST", "clickhouse")
    port = int(os.getenv("CLICKHOUSE_PORT", 9000))
    user = os.getenv("CLICKHOUSE_USER", "default")
    password = os.getenv("CLICKHOUSE_PASSWORD", "")
    return CHClient(host=host, port=port, user=user, password=password)

# Postgres async
DATABASE_URL = f"postgresql+asyncpg://{os.getenv('POSTGRES_USER','app')}:{os.getenv('POSTGRES_PASSWORD','supersecret')}@{os.getenv('POSTGRES_HOST','postgres')}:{os.getenv('POSTGRES_PORT',5432)}/{os.getenv('POSTGRES_DB','appdb')}"
engine = create_async_engine(DATABASE_URL, echo=False, future=True)
AsyncSessionLocal = sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
