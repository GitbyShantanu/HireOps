import logging
import os
from dotenv import load_dotenv
from sqlalchemy import select

from src.config.logger import setup_logging
from src.database import SessionLocal
from src.models.employee_model import Employee
from src.security import hash_password

load_dotenv()
setup_logging()
logger = logging.getLogger("seed_employees")


# Helper function to read required environment variables safely.
def get_env(name):
    value = os.getenv(name)
    if not value:
        raise ValueError(f"{name} is missing in .env")
    return value


def seed_employees():
    hr_email = get_env("SEED_HR_EMAIL")
    hr_password = get_env("SEED_HR_PASSWORD")
    manager_email = get_env("SEED_MANAGER_EMAIL")
    manager_password = get_env("SEED_MANAGER_PASSWORD")

    seed_data = [
        {
            "name": "Priya",
            "email": hr_email.strip().lower(),
            "password": hr_password,
            "role": "HR_ADMIN",
            "department": "HR",
        },
        {
            "name": "Rohan",
            "email": manager_email.strip().lower(),
            "password": manager_password,
            "role": "MANAGER",
            "department": "Engineering",
        },
    ]

    db = SessionLocal()
    inserted_count = 0
    skipped_count = 0

    try:
        for emp in seed_data:
            stmt = select(Employee).where(Employee.email == emp["email"])
            db_emp = db.execute(stmt).scalar_one_or_none()

            if db_emp is None:
                db_emp = Employee(
                    name=emp["name"],
                    email=emp["email"],
                    password_hash=hash_password(emp["password"]),
                    role=emp["role"],
                    department=emp["department"],
                )
                db.add(db_emp)
                db.commit()
                inserted_count += 1
                logger.info("Employee %s seeded successfully", emp["name"])
            else:
                skipped_count += 1
                logger.warning("Employee with %s already exists (skipped)", emp["email"])

        logger.info("Seeding summary | inserted=%s | skipped=%s", inserted_count, skipped_count)

    except Exception as e:
        db.rollback()
        logger.exception("Error seeding employees: %s", e)
        raise

    finally:
        db.close() 


if __name__ == "__main__":
    logger.info("Starting employee seeding...")
    seed_employees()
    logger.info("Employee seeding completed!")