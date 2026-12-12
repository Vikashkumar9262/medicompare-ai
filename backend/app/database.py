from sqlalchemy import create_engine, String, Text, Integer, ForeignKey, Numeric, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, relationship
from .config import DATABASE_URL

class Base(DeclarativeBase): pass

class Medicine(Base):
    __tablename__ = 'medicines'
    id: Mapped[int] = mapped_column(primary_key=True)
    external_id: Mapped[str] = mapped_column(String(120), unique=True)
    brand: Mapped[str] = mapped_column(String(200), index=True)
    manufacturer: Mapped[str] = mapped_column(String(200))
    composition: Mapped[str] = mapped_column(Text)
    signature: Mapped[str | None] = mapped_column(Text, index=True, nullable=True)
    form: Mapped[str] = mapped_column(String(80))
    route: Mapped[str] = mapped_column(String(80))
    release: Mapped[str] = mapped_column(String(80))
    source: Mapped[str] = mapped_column(String(200))
    source_url: Mapped[str] = mapped_column(Text, default='')
    generic: Mapped[bool] = mapped_column(default=False)
    demo: Mapped[bool] = mapped_column(default=False)
    reviewed: Mapped[bool] = mapped_column(default=False)
    offers: Mapped[list['Offer']] = relationship(back_populates='medicine', cascade='all, delete-orphan')

class Offer(Base):
    __tablename__ = 'offers'
    __table_args__ = (UniqueConstraint('medicine_id','seller','observed_at','pack_units', name='uq_offer'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    medicine_id: Mapped[int] = mapped_column(ForeignKey('medicines.id'), index=True)
    seller: Mapped[str] = mapped_column(String(200))
    price: Mapped[float] = mapped_column(Numeric(12,2))
    pack_units: Mapped[int] = mapped_column(Integer)
    observed_at: Mapped[str] = mapped_column(String(10))
    kind: Mapped[str] = mapped_column(String(40))
    source_url: Mapped[str] = mapped_column(Text, default='')
    medicine: Mapped[Medicine] = relationship(back_populates='offers')

engine = create_engine(DATABASE_URL, connect_args={'check_same_thread':False} if DATABASE_URL.startswith('sqlite') else {}, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
def get_db():
    with SessionLocal() as db: yield db

def init_db(): Base.metadata.create_all(engine)
