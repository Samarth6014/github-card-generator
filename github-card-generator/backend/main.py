from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ADK Imports
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.memory import InMemoryMemoryService
from google.genai import types

# Local Imports
from agent import github_card_agent

app = FastAPI(title="GitHub Dev Card Generator API")

# 7. Add CORS middleware allowing all origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure static directory exists
STATIC_DIR = Path("static/cards")
STATIC_DIR.mkdir(parents=True, exist_ok=True)

# 2. Sets up InMemorySessionService and InMemoryMemoryService
session_service = InMemorySessionService()
memory_service = InMemoryMemoryService()

# 3. Creates a Runner bound to the agent and services
runner = Runner(
    app_name="github_dev_card_app",
    agent=github_card_agent,
    session_service=session_service,
    memory_service=memory_service
)

class GenerateRequest(BaseModel):
    username: str

# 4. Exposes POST /generate endpoint
@app.post("/generate")
async def generate(request: GenerateRequest):
    username = request.username
    if not username:
        raise HTTPException(status_code=400, detail="Username is required")

    print(f"Generating card for user: {username}")

    # Wrap message for the runner
    user_message = types.Content(
        role="user",
        parts=[types.Part.from_text(text=f"Generate a dev card for {username}")]
    )

    try:
        # Ensure session exists
        try:
            await session_service.get_session(user_id="default_user", session_id=username)
            print(f"Session already exists for {username}")
        except Exception as e:
            print(f"Creating new session for {username}")
            await session_service.create_session(
                user_id="default_user", 
                session_id=username, 
                app_name="github_dev_card_app"
            )

        # Run the agent using the async runner
        # Use run_async to consume events properly in an async environment
        events = runner.run_async(
            user_id="default_user",
            session_id=username,
            new_message=user_message
        )

        final_text = ""
        async for event in events:
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        final_text += part.text

        print(f"Agent finished for {username}. Response: {final_text[:50]}...")

        # Verify card creation
        card_path = STATIC_DIR / f"{username}.html"
        if not card_path.exists():
            print(f"ERROR: Card file not found at {card_path}")
            return {
                "error": "Agent finished but card file was not found.",
                "agent_response": final_text
            }

        return {
            "username": username,
            "card_url": f"/card/{username}",
            "message": "Card generated successfully!"
        }

    except Exception as e:
        print(f"CRITICAL ERROR in /generate: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

# 5. Exposes GET /card/{username} to serve saved cards
@app.get("/card/{username}")
async def get_card(username: str):
    card_path = STATIC_DIR / f"{username}.html"
    if not card_path.exists():
        raise HTTPException(status_code=404, detail="Card not found")
    return FileResponse(card_path)

# 6. Exposes GET /health for Cloud Run health checks
@app.get("/health")
async def health():
    return {"status": "healthy"}

# Also serve the whole static directory if needed
app.mount("/static", StaticFiles(directory="static"), name="static")

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=6666)

