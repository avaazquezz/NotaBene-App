# Import all models here so that Alembic's env.py picks up Base.metadata
# and autogenerate/upgrade works correctly.

from app.models.user import User
from app.models.team import Team
from app.models.team_member import TeamMember
from app.models.project import Project
from app.models.experiment import Experiment
from app.models.exp_step import ExpStep
from app.models.exp_note import ExpNote
from app.models.exp_file import ExpFile
from app.models.protocol import Protocol
from app.models.inventory import Inventory
from app.models.inventory_batch import InventoryBatch
from app.models.order import Order
from app.models.animal import Animal
from app.models.animal_comment import AnimalComment  # noqa: F401
from app.models.animal_facility import Mating, Litter, Cohort, CohortAnimal
from app.models.alert import Alert
from app.models.refresh_token import RefreshToken
from app.models.admin_audit_log import AdminAuditLog
from app.models.system_announcement import SystemAnnouncement

__all__ = [
    "User",
    "Team",
    "TeamMember",
    "Project",
    "Experiment",
    "ExpStep",
    "ExpNote",
    "ExpFile",
    "Protocol",
    "Inventory",
    "InventoryBatch",
    "Order",
    "Animal",
    "AnimalComment",
    "Mating", "Litter", "Cohort", "CohortAnimal",
    "Alert",
    "RefreshToken",
    "AdminAuditLog",
    "SystemAnnouncement",
]
