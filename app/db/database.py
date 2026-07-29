from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session 
from contextlib import contextmanager

DATABASE_URL = "mysql+pymysql://root:ukardeparth48@localhost:3306/ride_hailing"

engine = create_engine(DATABASE_URL, pool_pre_ping=True, echo=False,)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

@contextmanager
def get_db_session():

    session: Session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db() -> None:

    from app.db.models import Base
    Base.metadata.create_all(bind=engine)
