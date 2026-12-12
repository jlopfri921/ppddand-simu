import os
from sqlalchemy import create_engine, URL
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass

def database_url():
    return URL.create("postgresql+psycopg", username=os.environ["PGUSER"],
                      password=os.environ["PGPASSWORD"], host=os.environ["PGHOST"],
                      database=os.environ["PGDATABASE"])

def engine():
    return create_engine(database_url(), pool_pre_ping=True)
