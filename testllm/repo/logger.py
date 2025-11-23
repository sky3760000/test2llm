import json
from datetime import datetime
from sqlalchemy import Column, Integer, Text, DateTime
from sqlalchemy.exc import SQLAlchemyError
from repo.db import LogBase, LogSessionLocal, Log_engine

class RequestLog(LogBase):
    __tablename__ = 'request_logs'
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    request_json = Column(Text, nullable=True)
    response_json = Column(Text, nullable=True)

def init_db_and_log_request(request_body=None, log_id=None, response_body=None):
    """If log_id provided -> update response for that id. Otherwise create a new request row and return id."""
    if not Log_engine:
        # DB not configured; nothing to log. Return None or a pseudo id.
        return None
    LogBase.metadata.create_all(bind=Log_engine)
    db = LogSessionLocal()
    try:
        if log_id:
            # update existing
            row = db.query(RequestLog).filter(RequestLog.id==log_id).first()
            if row:
                if response_body is not None:
                    row.response_json = json.dumps(response_body)
                db.commit()
                return log_id
            return None
        else:
            r = RequestLog(request_json=json.dumps(request_body) if request_body else None)
            db.add(r)
            db.commit()
            db.refresh(r)
            return r.id
    except SQLAlchemyError:
        db.rollback()
        return None
    finally:
        db.close()
