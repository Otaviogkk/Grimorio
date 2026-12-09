import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from fast_zero.app import (
    app,
    database,
    habilidades,
    itens,
    personagens,
    tokens,
    usuarios,
)
from fast_zero.models import table_registry


@pytest.fixture
def client():
    database.clear()
    usuarios.clear()
    personagens.clear()
    tokens.clear()
    habilidades.clear()
    itens.clear()
    return TestClient(app)


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    table_registry.metadata.create_all(engine)

    with Session(engine) as session:
        yield session

    table_registry.metadata.drop_all(engine)
    engine.dispose()
