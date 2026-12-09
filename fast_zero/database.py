from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from fast_zero.settings import Settings


@lru_cache
def get_engine() -> Engine:
    return create_engine(Settings().DATABASE_URL)


def get_session() -> Generator[Session]:
    with Session(get_engine()) as session:
        yield session
