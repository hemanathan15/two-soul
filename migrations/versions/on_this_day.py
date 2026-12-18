"""on this day memory fields and shares

Revision ID: on_this_day_001
Revises: theme_studio_001
"""
from alembic import op
import sqlalchemy as sa

revision = "on_this_day_001"
down_revision = "theme_studio_001"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("memory") as batch_op:
        batch_op.add_column(sa.Column("is_favourite", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.add_column(sa.Column("category", sa.String(length=30), nullable=False, server_default="memory"))
        batch_op.add_column(sa.Column("media_url", sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column("media_type", sa.String(length=20), nullable=True))
    op.execute("UPDATE memory SET is_favourite = favourite")
    with op.batch_alter_table("memory") as batch_op:
        batch_op.drop_column("favourite")
    op.create_table(
        "memory_share",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("memory_id", sa.Integer(), sa.ForeignKey("memory.id"), nullable=False),
        sa.Column("token", sa.String(length=64), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("token"),
    )
    op.create_index("ix_memory_share_token", "memory_share", ["token"], unique=True)


def downgrade():
    op.drop_index("ix_memory_share_token", table_name="memory_share")
    op.drop_table("memory_share")
    with op.batch_alter_table("memory") as batch_op:
        batch_op.drop_column("media_type")
        batch_op.drop_column("media_url")
        batch_op.drop_column("category")
        batch_op.drop_column("is_favourite")
        batch_op.add_column(sa.Column("favourite", sa.Boolean(), nullable=False, server_default=sa.false()))
