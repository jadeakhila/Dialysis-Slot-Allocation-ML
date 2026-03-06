from sqlalchemy import create_engine, Column, Integer, String, Boolean
from sqlalchemy.orm import sessionmaker, declarative_base
from werkzeug.security import generate_password_hash

engine = create_engine("sqlite:///patients.db", future=True)
Base = declarative_base()

class Admin(Base):
    __tablename__ = "admins"
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False)
    password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)

Base.metadata.create_all(bind=engine)

Session = sessionmaker(bind=engine)
s = Session()

# NEW ADMIN CREDENTIALS
NEW_USERNAME = "admin2"
NEW_PASSWORD = "admin2"

if not s.query(Admin).filter_by(username=NEW_USERNAME).first():
    admin = Admin(
        username=NEW_USERNAME,
        password=generate_password_hash(NEW_PASSWORD),
        is_active=True
    )
    s.add(admin)
    s.commit()
    print("✅ New admin created → admin2 / admin2")
else:
    print("⚠️ Admin already exists")

s.close()
