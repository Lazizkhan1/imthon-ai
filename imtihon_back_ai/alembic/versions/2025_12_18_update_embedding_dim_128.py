"""Update student_faces.embedding dimension to 128

Revision ID: 2025_12_18_embedding128
Revises: ed8d99f4f074
Create Date: 2025-12-18

"""

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

# revision identifiers, used by Alembic.
revision = "2025_12_18_embedding128"
down_revision = "ed8d99f4f074"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # NOTE: Changing vector dimension requires recreating the column.
    # If you have existing data you want to keep, you'll need a more complex migration.
    op.alter_column(
        "student_faces",
        "embedding",
        type_=Vector(dim=128),
        existing_type=Vector(dim=512),
        existing_nullable=True,
        nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "student_faces",
        "embedding",
        type_=Vector(dim=512),
        existing_type=Vector(dim=128),
        existing_nullable=False,
        nullable=True,
    )

