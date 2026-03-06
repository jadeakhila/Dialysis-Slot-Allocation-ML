from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker

engine = create_engine('sqlite:///patients.db', connect_args={'check_same_thread': False})
Base = declarative_base()

class Patient(Base):
    __tablename__ = 'patients'
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True)
    password = Column(String(50))
    slot_date = Column(String(50))
    slot_time = Column(String(50))
    machine_no = Column(String(50))
    urgency = Column(Integer)  # ✅ very important

Base.metadata.create_all(engine)
