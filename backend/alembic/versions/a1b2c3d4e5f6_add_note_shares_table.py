"""add note_shares table

Revision ID: a1b2c3d4e5f6
Revises: 76f1389e51d9
Create Date: 2026-02-14 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = '76f1389e51d9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    permission_level = sa.Enum('read', 'edit', name='permission_level')
    permission_level.create(op.get_bind(), checkfirst=True)

    op.create_table(
        'note_shares',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('note_id', sa.Integer(), nullable=False),
        sa.Column('shared_with_id', sa.Integer(), nullable=False),
        sa.Column('permission', permission_level, server_default='read', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['note_id'], ['notes.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['shared_with_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('note_id', 'shared_with_id', name='uq_note_shares_note_user'),
    )
    op.create_index(op.f('ix_note_shares_note_id'), 'note_shares', ['note_id'])
    op.create_index(op.f('ix_note_shares_shared_with_id'), 'note_shares', ['shared_with_id'])


def downgrade() -> None:
    op.drop_index(op.f('ix_note_shares_shared_with_id'), table_name='note_shares')
    op.drop_index(op.f('ix_note_shares_note_id'), table_name='note_shares')
    op.drop_table('note_shares')
    sa.Enum(name='permission_level').drop(op.get_bind(), checkfirst=True)
