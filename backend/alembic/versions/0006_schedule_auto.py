"""schedule: map items and auto flag

Revision ID: 0006
Revises: 0005
"""
from alembic import op
import sqlalchemy as sa


revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('schedule_items', schema=None) as batch_op:
        batch_op.add_column(sa.Column('map_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('map_node_id', sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column('auto', sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.create_foreign_key('fk_schedule_items_map_id', 'roadmap_maps', ['map_id'], ['id'], ondelete='CASCADE')


def downgrade() -> None:
    with op.batch_alter_table('schedule_items', schema=None) as batch_op:
        batch_op.drop_constraint('fk_schedule_items_map_id', type_='foreignkey')
        batch_op.drop_column('auto')
        batch_op.drop_column('map_node_id')
        batch_op.drop_column('map_id')
