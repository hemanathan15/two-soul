"""theme studio tables

Revision ID: theme_studio_001
Revises: 6dde31a267fd
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "theme_studio_001"
down_revision = "6dde31a267fd"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    json_type = postgresql.JSONB() if bind.dialect.name == "postgresql" else sa.JSON()
    op.create_table(
        "theme",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("template_key", sa.String(length=50), nullable=False),
        sa.Column("configuration", json_type, nullable=False),
        sa.Column("published", sa.Boolean(), nullable=False),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("user.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_table(
        "theme_setting",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("theme_id", sa.Integer(), sa.ForeignKey("theme.id"), nullable=False),
        sa.Column("key", sa.String(length=80), nullable=False),
        sa.Column("value", json_type, nullable=False),
    )
    op.create_table(
        "customer_theme_assignment",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("page_id", sa.Integer(), sa.ForeignKey("shared_page.id"), nullable=False),
        sa.Column("theme_id", sa.Integer(), sa.ForeignKey("theme.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("page_id"),
    )
    with op.batch_alter_table("shared_page") as batch_op:
        batch_op.add_column(sa.Column("theme_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key("fk_shared_page_theme_id_theme", "theme", ["theme_id"], ["id"])


def downgrade():
    with op.batch_alter_table("shared_page") as batch_op:
        batch_op.drop_constraint("fk_shared_page_theme_id_theme", type_="foreignkey")
        batch_op.drop_column("theme_id")
    op.drop_table("customer_theme_assignment")
    op.drop_table("theme_setting")
    op.drop_table("theme")
