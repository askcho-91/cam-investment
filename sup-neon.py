#migrate all tables record from supabase to neon
from os import getenv

from dotenv import load_dotenv
from sqlalchemy import create_engine

from sqlalchemy.orm import sessionmaker

from app.core.models import SupportConversation, SupportMessages, User, WatchlistItem
load_dotenv()


NEON_DATABASE_URL = getenv("NEON_DATABASE_URL", "")
SUPABASE_DATABASE_URL = getenv("SUPABASE_DATABASE_URL", "")

print("NEON_DATABASE_URL:", NEON_DATABASE_URL)
print("SUPABASE_DATABASE_URL:", SUPABASE_DATABASE_URL)
neon_engine = create_engine(
    NEON_DATABASE_URL,
    echo=False,
    future=True,
    execution_options={"compiled_cache": None},
    pool_pre_ping=True,
)

supabase_engine = create_engine(
    SUPABASE_DATABASE_URL,
    echo=False,
    future=True,
    execution_options={"compiled_cache": None},
    pool_pre_ping=True,
)

neon_session = sessionmaker(bind=neon_engine, autocommit=False)
supabase_session = sessionmaker(bind=supabase_engine, autocommit=False)




tables = {
    'User': User,
    'SupportConversation': SupportConversation,
    'SupportMessages': SupportMessages,
    'WatchlistItem': WatchlistItem,
}


def migrate_table_data(table_name: str):
    if table_name not in tables:
        print(f"Table {table_name} not found.")
        return

    table_class = tables[table_name]

    with supabase_session() as supabase_sess, neon_session() as neon_sess:
        # Fetch all records from the Supabase table
        records = supabase_sess.query(table_class).all()

        # Insert records into the Neon table
        for record in records:
            neon_sess.merge(record)  # Use merge to handle existing records

        neon_sess.commit()
        print(f"Migrated {len(records)} records from {table_name} to Neon.")


for table_name in tables.keys():
    migrate_table_data(table_name)