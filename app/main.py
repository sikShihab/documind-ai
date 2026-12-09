
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.retrieval.vector_store import VectorStore
from app.services.answer_generator import AnswerGenerator


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Initializing DocuMind AI...")

    app.state.vector_store = VectorStore()
    app.state.answer_generator = AnswerGenerator()

    print("DocuMind AI is ready.")

    yield

    print("Shutting down DocuMind AI...")


app = FastAPI(
    title="DocuMind AI",
    description="A source-grounded PDF question-answering system.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(router)


@app.get("/")
async def root():
    return {
        "message": "Welcome to DocuMind AI",
        "status": "running",
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "DocuMind AI",
    }
