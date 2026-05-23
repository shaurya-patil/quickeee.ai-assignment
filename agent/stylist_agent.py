import os
import json
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from tenacity import retry, stop_after_attempt, wait_exponential

from rag.retriever import retrieve_products
from cache.semantic_cache import get_cached_response, set_cached_response

# Load environment variables
load_dotenv()

# Initialize ChatGroq at module level
llm = ChatGroq(
    model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
    temperature=0.7,
    groq_api_key=os.getenv("GROQ_API_KEY")
)

# Define the prompt template
prompt_template = ChatPromptTemplate.from_messages([
    ("system", """You are a world-class luxury fashion stylist. You always recommend outfits that are cohesive, occasion-appropriate, and stylish. You reason through fashion rules (especially color harmonies like neutral, complement, analogic, triad) before making recommendations."""),
    ("human", """Based on the following user request and available products, recommend the best outfit combination.

User Request: {user_prompt}

Available Products:
{retrieved_products}

Instructions:
1. Review the retrieved products carefully.
2. Select the best matching items (e.g. top and bottom) that fit the user's request.
3. Return ONLY a valid JSON object with no extra text, no markdown fences, no explanation outside the JSON.

The JSON must have exactly these keys:
- "recommended_items": a list of objects, each with: "name", "category", "color", "dominant_hex", "price", "image_url", "product_url", "source", "why_it_works" (Per-item color theory reason from you).
- "total_price": a string summing all prices (e.g., "₹3,780")
- "stylist_note": a 2-3 sentence luxurious explanation of why the pieces work together
- "color_harmony_used": Which color theory rule was applied (e.g., "neutral + analogic", "complement", "triad", "neutral")

Return only the JSON object.""")
])


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
async def _call_llm_with_retry(chain, inputs):
    """Call the LLM chain with retry logic for transient errors."""
    return await chain.ainvoke(inputs)


async def get_outfit_recommendation(user_prompt: str) -> dict:
    """
    Get an outfit recommendation based on user prompt.
    
    Args:
        user_prompt: The user's styling request
    
    Returns:
        Dictionary containing recommended items, total price, and stylist note
    """
    # Check cache first
    cached_response = get_cached_response(user_prompt)
    if cached_response is not None:
        print("Cache hit! Returning cached response.")
        cached_response["cache_hit"] = True
        return cached_response
    
    # Retrieve relevant products from RAG
    top_k = int(os.getenv("TOP_K_RESULTS", 5))
    products = retrieve_products(user_prompt, top_k=top_k)
    
    # Format products as JSON list so LLM gets all details like image_url and dominant_hex
    formatted_products = "\n".join([
        json.dumps({k: v for k, v in p.items() if k != "relevance_score"})
        for p in products
    ])
    
    # Build the chain
    chain = prompt_template | llm | StrOutputParser()
    
    # Call LLM with retry logic
    try:
        raw_output = await _call_llm_with_retry(chain, {
            "user_prompt": user_prompt,
            "retrieved_products": formatted_products
        })
    except Exception as e:
        return {"error": f"Failed to get LLM response after retries: {str(e)}"}
    
    # Parse JSON response
    try:
        # Remove markdown code block if present
        clean_output = raw_output.strip()
        if clean_output.startswith("```json"):
            clean_output = clean_output[7:]
        elif clean_output.startswith("```"):
            clean_output = clean_output[3:]
        if clean_output.endswith("```"):
            clean_output = clean_output[:-3]
            
        result = json.loads(clean_output.strip())
    except json.JSONDecodeError:
        return {"error": f"LLM returned invalid JSON. Raw response: {raw_output}"}
    
    result["cache_hit"] = False
    
    # Cache the result
    set_cached_response(user_prompt, result)
    
    return result
