"""add_exit_state_column"""

from alembic import op

import sqlalchemy as sa


revision = "add_exit_state_column"

down_revision = "add_live_order_tracking_columns"

branch_labels = None

depends_on = None


def upgrade():

    op.add_column(
        "trades",
        sa.Column("exit_state", sa.String(500), nullable=True)
    )


def downgrade():

    op.drop_column("trades", "exit_state")
