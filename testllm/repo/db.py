import os
from sqlalchemy import create_engine, MetaData
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

load_dotenv()

# Vectorstore (Postgres) connection string read by repo/vectorstore.py via env
VECTORSTORE_DB_URL = os.getenv('VECTORSTORE_DB_URL')

# MySQL logging DB (SQLAlchemy URL)
MYSQL_LOG_DB = os.getenv('MYSQL_LOG_DB')

# SQLAlchemy engine & session for MySQL logging (if provided)
Log_engine = None
LogSessionLocal = None
LogBase = declarative_base()

if MYSQL_LOG_DB:
    Log_engine = create_engine(MYSQL_LOG_DB, pool_pre_ping=True)
    LogSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=Log_engine)
