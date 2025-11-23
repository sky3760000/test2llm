from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from repo.tools import run_forecast_pipeline
from repo.logger import init_db_and_log_request

router = APIRouter()

class ForecastRequest(BaseModel):
    company: str
    quarters: int = 2

@router.post('/forecast')
async def forecast(req: ForecastRequest, request: Request):
    # Log request and get a log id
    log_id = init_db_and_log_request(request_body=req.dict())
    try:
        result = run_forecast_pipeline(company=req.company, quarters=req.quarters)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    # Log result (updates the same log id)
    init_db_and_log_request(log_id=log_id, response_body=result)
    return result
