from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import FeeRule, Requirement
from scripts.seed_test_data import seed


def make_session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def test_seed_creates_data_once():
    with make_session() as db:
        first = seed(db)
        second = seed(db)
        assert first["created"] is True
        assert second["created"] is False
        assert len(list(db.scalars(select(Requirement)))) == first["requirements"]


def test_seed_never_marks_anything_verified():
    with make_session() as db:
        seed(db)
        assert not any(r.verified for r in db.scalars(select(Requirement)))
        assert not any(f.verified for f in db.scalars(select(FeeRule)))