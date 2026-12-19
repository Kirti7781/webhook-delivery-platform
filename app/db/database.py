
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL is not configured")


TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

engine = create_engine(
    DATABASE_URL,
    echo=True
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)

if TEST_DATABASE_URL:
    test_engine = create_engine(
        TEST_DATABASE_URL,
        echo=False
    )

    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False
    )
else:
    test_engine = None
    TestingSessionLocal = None


class Base(DeclarativeBase):
    pass
