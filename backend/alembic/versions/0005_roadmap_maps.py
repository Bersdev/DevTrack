"""roadmap maps

Revision ID: 0005
Revises: 0004
"""
from alembic import op
import sqlalchemy as sa
import app.core.database


revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('roadmap_maps',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('source', sa.String(length=20), nullable=False),
    sa.Column('graph_json', sa.Text(), nullable=False),
    sa.Column('created_at', app.core.database.UTCDateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('roadmap_maps', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_roadmap_maps_user_id'), ['user_id'], unique=False)

    op.create_table('roadmap_map_progress',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('map_id', sa.Integer(), nullable=False),
    sa.Column('node_id', sa.String(length=64), nullable=False),
    sa.Column('status', sa.String(length=12), nullable=False),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('updated_at', app.core.database.UTCDateTime(), nullable=False),
    sa.ForeignKeyConstraint(['map_id'], ['roadmap_maps.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('map_id', 'node_id', name='uq_map_node')
    )
    with op.batch_alter_table('roadmap_map_progress', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_roadmap_map_progress_map_id'), ['map_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_roadmap_map_progress_user_id'), ['user_id'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('roadmap_map_progress', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_roadmap_map_progress_user_id'))
        batch_op.drop_index(batch_op.f('ix_roadmap_map_progress_map_id'))
    op.drop_table('roadmap_map_progress')
    with op.batch_alter_table('roadmap_maps', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_roadmap_maps_user_id'))
    op.drop_table('roadmap_maps')
