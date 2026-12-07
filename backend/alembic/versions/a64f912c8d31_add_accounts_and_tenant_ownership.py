"""Add accounts, user-owned records, and per-user discovery state.

Revision ID: a64f912c8d31
Revises: 9c7f2d4e1a60
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite

revision = "a64f912c8d31"
down_revision = "9c7f2d4e1a60"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("display_name", sa.String(128), nullable=False),
        sa.Column("role", sa.String(16), nullable=False, server_default="user"),
        sa.Column("password_hash", sa.String(512), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("setup_pending", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_email", "users", ["email"])
    op.create_table(
        "auth_sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("csrf_hash", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index("ix_auth_sessions_user_id", "auth_sessions", ["user_id"])
    op.create_index("ix_auth_sessions_expires_at", "auth_sessions", ["expires_at"])
    op.create_table(
        "password_reset_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index("ix_password_reset_tokens_user_id", "password_reset_tokens", ["user_id"])
    op.create_table(
        "login_attempts",
        sa.Column("identity_hash", sa.String(64), primary_key=True),
        sa.Column("failures", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("window_started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("blocked_until", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_table(
        "user_activity",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_user_activity_user_id", "user_activity", ["user_id"])
    op.create_index("ix_user_activity_occurred_at", "user_activity", ["occurred_at"])
    op.create_table(
        "user_settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("key", sa.String(64), nullable=False),
        sa.Column("value", sqlite.JSON(), nullable=False),
        sa.Column("encrypted_credentials", sqlite.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "key", name="uq_user_settings_user_key"),
    )
    op.create_index("ix_user_settings_user_id", "user_settings", ["user_id"])
    op.create_table(
        "user_discovery_states",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("discovery_id", sa.Integer(), sa.ForeignKey("discoveries.id", ondelete="CASCADE"), nullable=False),
        sa.Column("is_bookmarked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_dismissed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.UniqueConstraint("user_id", "discovery_id", name="uq_user_discovery_state"),
    )
    op.create_index("ix_user_discovery_states_user_id", "user_discovery_states", ["user_id"])
    op.create_index("ix_user_discovery_states_discovery_id", "user_discovery_states", ["discovery_id"])

    connection = op.get_bind()
    connection.execute(
        sa.text(
            "INSERT INTO users (id, email, display_name, role, password_hash, is_active, setup_pending, created_at) "
            "VALUES (1, 'admin@local.invalid', 'Initial administrator', 'admin', NULL, 1, 1, CURRENT_TIMESTAMP)"
        )
    )
    for table in ("missions", "briefings", "skills", "skill_assessments", "review_reminders", "projects"):
        op.add_column(table, sa.Column("owner_id", sa.Integer(), nullable=True))
        op.create_index(f"ix_{table}_owner_id", table, ["owner_id"])
        connection.execute(sa.text(f"UPDATE {table} SET owner_id = 1"))
        with op.batch_alter_table(table) as batch:
            batch.alter_column("owner_id", existing_type=sa.Integer(), nullable=False)
            batch.create_foreign_key(f"fk_{table}_owner_id_users", "users", ["owner_id"], ["id"], ondelete="CASCADE")

    with op.batch_alter_table(
        "briefings",
        naming_convention={"uq": "uq_%(table_name)s_%(column_0_name)s"},
    ) as batch:
        batch.drop_constraint("uq_briefings_briefing_date", type_="unique")
        batch.create_unique_constraint("uq_briefings_owner_date", ["owner_id", "briefing_date"])
    with op.batch_alter_table(
        "skills",
        naming_convention={"uq": "uq_%(table_name)s_%(column_0_name)s"},
    ) as batch:
        batch.drop_constraint("uq_skills_name", type_="unique")
        batch.create_unique_constraint("uq_skills_owner_name", ["owner_id", "name"])

    connection.execute(
        sa.text(
            "INSERT INTO user_discovery_states (user_id, discovery_id, is_bookmarked, is_read, is_dismissed) "
            "SELECT 1, id, is_bookmarked, is_read, is_dismissed FROM discoveries "
            "WHERE is_bookmarked = 1 OR is_read = 1 OR is_dismissed = 1"
        )
    )
    connection.execute(
        sa.text("UPDATE discoveries SET is_bookmarked = 0, is_read = 0, is_dismissed = 0")
    )

    settings = connection.execute(
        sa.text("SELECT key, value FROM app_settings WHERE key IN ('career_profile', 'llm_provider')")
    ).mappings()
    for row in settings:
        key = row["key"]
        if key == "career_profile":
            value = row["value"]
            encrypted_credentials = "{}"
            connection.execute(
                sa.text(
                    "INSERT INTO user_settings (user_id, key, value, encrypted_credentials, updated_at) "
                    "VALUES (1, 'career_profile', :value, :credentials, CURRENT_TIMESTAMP)"
                ),
                {"value": value, "credentials": encrypted_credentials},
            )


def downgrade() -> None:
    raise RuntimeError("Account ownership migration is intentionally irreversible to protect user data.")
