from alembic import context
from twiggy.db import get_engine
from twiggy.models import Base


def migrate(connection):
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


existing_connection = context.config.attributes.get("connection")
if existing_connection is not None:
    migrate(existing_connection)
else:
    with get_engine().connect() as connection:
        migrate(connection)
