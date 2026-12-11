from alembic import context
from db import Base, engine
import models

def run():
    db = engine()
    with db.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
    db.dispose()

run()
