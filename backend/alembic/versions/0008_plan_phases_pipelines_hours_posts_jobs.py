"""plan phases pipelines hours posts jobs

Só acrescenta: tabelas novas e colunas que aceitam vazio. Nenhuma linha existente muda.

Revision ID: 0008
Revises: 0007
"""
from alembic import op
import sqlalchemy as sa
import app.core.database


revision = '0008'
down_revision = '0007'
branch_labels = None
depends_on = None


def _add_phase_link(table: str) -> None:
    """Coluna phase_id ligada a phases, sem recriar a tabela.

    No SQLite o modo batch recriaria a tabela (copia, apaga a original e renomeia). Com as chaves
    estrangeiras ligadas, apagar a original apagaria em cascata vídeos, semanas e atualizações.
    ALTER TABLE ADD COLUMN com REFERENCES não recria nada. No PostgreSQL a coluna e a chave
    entram direto, sem tocar nas linhas existentes. Sem ON DELETE: o serviço desliga as linhas
    antes de apagar uma fase.
    """
    if op.get_bind().dialect.name == 'sqlite':
        op.execute(f'ALTER TABLE {table} ADD COLUMN phase_id INTEGER REFERENCES phases (id)')
    else:
        op.add_column(table, sa.Column('phase_id', sa.Integer(), nullable=True))
        op.create_foreign_key(f'fk_{table}_phase_id_phases', table, 'phases', ['phase_id'], ['id'])


def _drop_phase_link(table: str) -> None:
    if op.get_bind().dialect.name != 'sqlite':
        op.drop_constraint(f'fk_{table}_phase_id_phases', table, type_='foreignkey')
    with op.batch_alter_table(table, schema=None) as batch_op:
        batch_op.drop_column('phase_id')


def upgrade() -> None:
    op.create_table('hour_targets',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('activity', sa.String(length=60), nullable=False),
    sa.Column('weekly_minutes', sa.Integer(), nullable=False),
    sa.Column('start_date', sa.Date(), nullable=True),
    sa.Column('end_date', sa.Date(), nullable=True),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('source_key', sa.String(length=80), nullable=True),
    sa.Column('created_at', app.core.database.UTCDateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('hour_targets', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_hour_targets_user_id'), ['user_id'], unique=False)

    op.create_table('jobs',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('company', sa.String(length=200), nullable=False),
    sa.Column('role', sa.String(length=200), nullable=False),
    sa.Column('priority', sa.Enum('first', 'also', 'later', 'watch', name='jobpriority', native_enum=False, length=20), nullable=False),
    sa.Column('url', sa.String(length=500), nullable=True),
    sa.Column('min_semester', sa.Integer(), nullable=True),
    sa.Column('status', sa.Enum('not_applied', 'applied', 'interview', 'offer', 'rejected', name='jobstatus', native_enum=False, length=20), nullable=False),
    sa.Column('status_date', sa.Date(), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('archived_at', app.core.database.UTCDateTime(), nullable=True),
    sa.Column('source_key', sa.String(length=80), nullable=True),
    sa.Column('created_at', app.core.database.UTCDateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('jobs', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_jobs_user_id'), ['user_id'], unique=False)

    op.create_table('phases',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('number', sa.String(length=10), nullable=False),
    sa.Column('name', sa.String(length=200), nullable=False),
    sa.Column('start_date', sa.Date(), nullable=True),
    sa.Column('end_date', sa.Date(), nullable=True),
    sa.Column('objective', sa.Text(), nullable=True),
    sa.Column('deliverable', sa.Text(), nullable=True),
    sa.Column('done_when', sa.Text(), nullable=True),
    sa.Column('status', sa.Enum('not_started', 'in_progress', 'done', name='phasestatus', native_enum=False, length=20), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('source_key', sa.String(length=80), nullable=True),
    sa.Column('created_at', app.core.database.UTCDateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('phases', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_phases_user_id'), ['user_id'], unique=False)

    op.create_table('pipeline_items',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('pipeline', sa.Enum('technology', 'book', 'academic', 'free_study', 'project', name='pipeline', native_enum=False, length=20), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('status', sa.Enum('planned', 'active', 'done', name='pipelinestatus', native_enum=False, length=20), nullable=False),
    sa.Column('start_date', sa.Date(), nullable=True),
    sa.Column('end_date', sa.Date(), nullable=True),
    sa.Column('deliverable', sa.Text(), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('phase_id', sa.Integer(), nullable=True),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('archived_at', app.core.database.UTCDateTime(), nullable=True),
    sa.Column('source_key', sa.String(length=80), nullable=True),
    sa.Column('created_at', app.core.database.UTCDateTime(), nullable=False),
    sa.ForeignKeyConstraint(['phase_id'], ['phases.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('pipeline_items', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_pipeline_items_user_id'), ['user_id'], unique=False)

    op.create_table('posts',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('kind', sa.Enum('project', 'short', name='postkind', native_enum=False, length=20), nullable=False),
    sa.Column('status', sa.Enum('planned', 'draft', 'published', name='poststatus', native_enum=False, length=20), nullable=False),
    sa.Column('planned_date', sa.Date(), nullable=True),
    sa.Column('url', sa.String(length=500), nullable=True),
    sa.Column('body', sa.Text(), nullable=True),
    sa.Column('project_id', sa.Integer(), nullable=True),
    sa.Column('phase_id', sa.Integer(), nullable=True),
    sa.Column('archived_at', app.core.database.UTCDateTime(), nullable=True),
    sa.Column('source_key', sa.String(length=80), nullable=True),
    sa.Column('created_at', app.core.database.UTCDateTime(), nullable=False),
    sa.ForeignKeyConstraint(['phase_id'], ['phases.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('posts', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_posts_user_id'), ['user_id'], unique=False)

    with op.batch_alter_table('courses', schema=None) as batch_op:
        batch_op.add_column(sa.Column('role', sa.Enum('main', 'complement', 'optional', name='courserole', native_enum=False, length=20), nullable=True))
        batch_op.add_column(sa.Column('cost', sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column('language', sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column('hours', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('why_watch', sa.Text(), nullable=True))
    _add_phase_link('courses')

    with op.batch_alter_table('projects', schema=None) as batch_op:
        batch_op.add_column(sa.Column('requirements', sa.Text(), nullable=True))
    _add_phase_link('projects')

    with op.batch_alter_table('study_sessions', schema=None) as batch_op:
        batch_op.add_column(sa.Column('activity', sa.String(length=60), nullable=True))



def downgrade() -> None:
    with op.batch_alter_table('study_sessions', schema=None) as batch_op:
        batch_op.drop_column('activity')

    _drop_phase_link('projects')
    with op.batch_alter_table('projects', schema=None) as batch_op:
        batch_op.drop_column('requirements')

    _drop_phase_link('courses')
    with op.batch_alter_table('courses', schema=None) as batch_op:
        batch_op.drop_column('why_watch')
        batch_op.drop_column('hours')
        batch_op.drop_column('language')
        batch_op.drop_column('cost')
        batch_op.drop_column('role')

    with op.batch_alter_table('posts', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_posts_user_id'))

    op.drop_table('posts')
    with op.batch_alter_table('pipeline_items', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_pipeline_items_user_id'))

    op.drop_table('pipeline_items')
    with op.batch_alter_table('phases', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_phases_user_id'))

    op.drop_table('phases')
    with op.batch_alter_table('jobs', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_jobs_user_id'))

    op.drop_table('jobs')
    with op.batch_alter_table('hour_targets', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_hour_targets_user_id'))

    op.drop_table('hour_targets')
