from fastapi import FastAPI
from .routes import cnn

app = FastAPI(title="Plant Diagnosis KBS API", version="1.0.0")

# سجل الـ routers
app.include_router(cnn.router, prefix="/cnn", tags=["CNN"])
