"""library: videos in courses

Revision ID: 0003
Revises: 0002
"""
from alembic import op
import sqlalchemy as sa
import app.core.database


revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('courses', schema=None) as batch_op:
        batch_op.add_column(sa.Column('description', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('technology_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('youtube_playlist_id', sa.String(length=64), nullable=True))
        batch_op.create_foreign_key('fk_courses_technology_id', 'technologies', ['technology_id'], ['id'], ondelete='SET NULL')

    op.create_table('course_videos',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('course_id', sa.Integer(), nullable=False),
    sa.Column('youtube_id', sa.String(length=11), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('duration_minutes', sa.Integer(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('completed_at', app.core.database.UTCDateTime(), nullable=True),
    sa.Column('last_position_seconds', sa.Integer(), nullable=False),
    sa.Column('last_watched_at', app.core.database.UTCDateTime(), nullable=True),
    sa.Column('created_at', app.core.database.UTCDateTime(), nullable=False),
    sa.ForeignKeyConstraint(['course_id'], ['courses.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('course_videos', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_course_videos_course_id'), ['course_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_course_videos_last_watched_at'), ['last_watched_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_course_videos_user_id'), ['user_id'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('course_videos', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_course_videos_user_id'))
        batch_op.drop_index(batch_op.f('ix_course_videos_last_watched_at'))
        batch_op.drop_index(batch_op.f('ix_course_videos_course_id'))
    op.drop_table('course_videos')

    with op.batch_alter_table('courses', schema=None) as batch_op:
        batch_op.drop_constraint('fk_courses_technology_id', type_='foreignkey')
        batch_op.drop_column('youtube_playlist_id')
        batch_op.drop_column('technology_id')
        batch_op.drop_column('description')
