"""theme store models

Revision ID: theme_store_001
Revises: on_this_day_001
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "theme_store_001"
down_revision = "on_this_day_001"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    json_type = postgresql.JSONB() if bind.dialect.name == "postgresql" else sa.JSON()
    op.create_table(
        "store_theme",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("theme_name", sa.String(length=120), nullable=False),
        sa.Column("theme_slug", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("preview_image", sa.String(length=255)),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column("is_premium", sa.Boolean(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("configuration", json_type, nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_store_theme_theme_slug", "store_theme", ["theme_slug"], unique=True)
    op.create_table(
        "user_theme",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("user.id"), nullable=False),
        sa.Column("theme_id", sa.Integer(), sa.ForeignKey("store_theme.id"), nullable=False),
        sa.Column("custom_settings", json_type, nullable=False),
        sa.Column("selected_at", sa.DateTime(), nullable=False),
    )


def downgrade():
    op.drop_table("user_theme")
    op.drop_index("ix_store_theme_theme_slug", table_name="store_theme")
    op.drop_table("store_theme")
