import os
from fastapi import FastAPI
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title='TCS Forecast Agent')

# include router
from router.forecast import router as forecast_router

app.include_router(forecast_router, prefix='')

@app.get('/ping')
def ping():
    return {'status':'ok'}    