"""schedule items

Revision ID: 0004
Revises: 0003
"""
from alembic import op
import sqlalchemy as sa
import app.core.database


revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('schedule_items',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('plan_date', sa.Date(), nullable=False),
    sa.Column('video_id', sa.Integer(), nullable=True),
    sa.Column('title', sa.String(length=200), nullable=True),
    sa.Column('planned_minutes', sa.Integer(), nullable=False),
    sa.Column('done_at', app.core.database.UTCDateTime(), nullable=True),
    sa.Column('created_at', app.core.database.UTCDateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['video_id'], ['course_videos.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('schedule_items', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_schedule_items_plan_date'), ['plan_date'], unique=False)
        batch_op.create_index(batch_op.f('ix_schedule_items_user_id'), ['user_id'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('schedule_items', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_schedule_items_user_id'))
        batch_op.drop_index(batch_op.f('ix_schedule_items_plan_date'))
    op.drop_table('schedule_items')
