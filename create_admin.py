from sqlalchemy import create_engine, Column, Integer, String, Boolean
from sqlalchemy.orm import sessionmaker, declarative_base
from werkzeug.security import generate_password_hash

# Connect to the same database your app uses
engine = create_engine("sqlite:///patients.db", future=True)
Base = declarative_base()

# Define the Admin table
class Admin(Base):
    __tablename__ = "admins"
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False)
    password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)

# Create table if it doesn't exist
Base.metadata.create_all(bind=engine)

# Open a DB session
SessionLocal = sessionmaker(bind=engine)
session = SessionLocal()

# Add admin user if not already there
if not session.query(Admin).filter_by(username="admin").first():
    admin = Admin(
        username="admin",
        password=generate_password_hash("admin123"),
        is_active=True
    )
    session.add(admin)
    session.commit()
    print("✅ Admin account created successfully (username: admin, password: admin123)")
else:
    print("⚠️ Admin already exists, nothing to change.")

session.close()
