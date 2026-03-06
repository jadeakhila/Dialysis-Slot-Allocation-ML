from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from werkzeug.security import generate_password_hash
from sqlalchemy import Column, Integer, String, Boolean
from sqlalchemy.orm import declarative_base

engine = create_engine("sqlite:///patients.db", future=True)
Base = declarative_base()

class Admin(Base):
    __tablename__ = "admins"
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False)
    password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)

SessionLocal = sessionmaker(bind=engine)
s = SessionLocal()

a = s.query(Admin).filter_by(username="admin").first()
if a:
    a.password = generate_password_hash("admin123")
    a.is_active = True
    s.add(a); s.commit()
    print("✅ Reset admin password to admin123")
else:
    print("❌ No admin row found")
s.close()
