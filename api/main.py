from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import uvicorn

from agent.stylist_agent import get_outfit_recommendation


# Pydantic models
class StyleRequest(BaseModel):
    prompt: str = Field(..., min_length=10)
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "prompt": "I have dark navy chinos, suggest a t-shirt for a summer rooftop party"
                }
            ]
        }
    }


class StyleResponse(BaseModel):
    recommended_items: list[dict]
    total_price: str
    stylist_note: str
    color_harmony_used: str
    cache_hit: bool = False


# Lifespan context manager
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("Quickeee Stylist API is live.")
    yield
    # Shutdown
    print("Quickeee Stylist API shutting down.")


# Create FastAPI app
app = FastAPI(
    title="Quickeee Luxury Stylist API",
    version="1.0.0",
    description="AI-powered outfit recommendation engine using RAG and Groq (Llama 3.3 70B).",
    lifespan=lifespan
)


@app.post(
    "/api/v1/style-me",
    response_model=StyleResponse,
    description="Returns a structured outfit recommendation with stylist note and total price."
)
async def style_me(request: StyleRequest):
    """
    Get personalized outfit recommendations based on your styling needs.
    """
    # Call the stylist agent
    result = await get_outfit_recommendation(request.prompt)
    
    # Check for errors
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    
    # Return structured response
    return StyleResponse(**result)


if __name__ == "__main__":
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=False)
