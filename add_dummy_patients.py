from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app import Patient, Base

# Create the database engine
engine = create_engine('sqlite:///patients.db')

# Bind the engine to metadata
Base.metadata.bind = engine

# Create a session
DBSession = sessionmaker(bind=engine)
session = DBSession()

# --- Clear existing patients to avoid UNIQUE constraint errors ---
session.query(Patient).delete()
session.commit()

# --- Add patients ---
patients = [
    Patient(name="Archana", password="archana123",
            slot_date="2025-07-07", slot_time="10:00 AM", machine_no="2", urgency=4),
    Patient(name="Ram", password="ram123",
            slot_date="2025-07-07", slot_time="11:00 AM", machine_no="1", urgency=2),
    Patient(name="John", password="john123",
            slot_date="2025-07-07", slot_time="12:00 PM", machine_no="3", urgency=5),  # Emergency alert
    Patient(name="Alice", password="alice123",
            slot_date="2025-07-07", slot_time="01:00 PM", machine_no="4", urgency=3),
]

# --- Add to the session and commit ---
session.add_all(patients)
session.commit()

print("✅ Dummy patients with emergency case added successfully!")
