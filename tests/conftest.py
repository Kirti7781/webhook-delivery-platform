
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.main import app
from app.db.database import Base, TEST_DATABASE_URL
from app.db.dependencies import get_db
from app.core.auth import get_current_tenant
from app.models.tenant import Tenant


@pytest.fixture(scope="session")
def test_engine():
    if not TEST_DATABASE_URL:
        pytest.fail("TEST_DATABASE_URL is not configured")

    engine = create_engine(TEST_DATABASE_URL, echo=False)

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    yield engine

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False
    )

    connection = test_engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def test_tenant(db_session):
    tenant = Tenant(name="Test Tenant")

    db_session.add(tenant)
    db_session.flush()

    return tenant


@pytest.fixture
def client(db_session, test_tenant):
    def override_get_db():
        yield db_session

    def override_get_current_tenant():
        return test_tenant

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_tenant] = override_get_current_tenant

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
