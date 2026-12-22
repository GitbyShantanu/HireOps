from src.models.candidate_model import Candidate
from src.models.employee_model import Employee
from src.models.onboarding_task_model import OnboardingTask

# Table toparyant (Base.metadata) madhe register hot nahi joparyant tyachi class file import hot nahi. 
# Jeva apan alembic/env.py madhe fakt import src.models lihto, teva __init__.py run houn sagle models ek sath Base.metadata madhe register hotat.
# Shortcut imports: Sagli kde from src.models import Candidate, Employee, OnboardingTask directly import hoil.  