
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter()


class AskRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Question about the PDF document",
    )


class Source(BaseModel):
    section: str
    page: int | None = None
    type: str
    label: str | None = None


class AskResponse(BaseModel):
    answer: str
    sources: list[Source]


@router.post("/ask", response_model=AskResponse)
async def ask_question(
    payload: AskRequest,
    request: Request,
):
    question = payload.question.strip()

    if not question:
        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty.",
        )

    try:
        vector_store = request.app.state.vector_store
        answer_generator = request.app.state.answer_generator

        retrieved_chunks = vector_store.search(
            question=question,
            top_k=5,
        )

        result = answer_generator.generate_answer(
            question=question,
            retrieved_chunks=retrieved_chunks,
        )

        return result

    except HTTPException:
        raise

    except Exception as error:
        print(f"Error processing question: {error}")

        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing your question.",
        ) from error
