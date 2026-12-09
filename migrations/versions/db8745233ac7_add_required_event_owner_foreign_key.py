from alembic import op
import sqlalchemy as sa

revision = "db8745233ac7"
down_revision = "419c956ecb4d"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("events", schema=None) as batch_op:
        batch_op.add_column(sa.Column("user_id", sa.Integer(), nullable=False))
        batch_op.create_foreign_key("fk_events_user_id_users", "users", ["user_id"], ["id"])


def downgrade():
    with op.batch_alter_table("events", schema=None) as batch_op:
        batch_op.drop_constraint("fk_events_user_id_users", type_="foreignkey")
        batch_op.drop_column("user_id")
