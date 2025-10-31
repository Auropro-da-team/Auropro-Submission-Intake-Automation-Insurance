import os
import sys
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# --- determine project directories ---
# Existing logic kept: PROJECT_ROOT is backend (one level above document-processor)
PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENTRYPOINT_DIR = PROJECT_ROOT / "entrypoint"
CONFIG_DIR = PROJECT_ROOT
CONFIG_FILE = ENTRYPOINT_DIR / "config.py"

# Ensure entrypoint and config directories are importable
if str(ENTRYPOINT_DIR) not in sys.path:
    sys.path.insert(0, str(ENTRYPOINT_DIR))
if str(CONFIG_DIR) not in sys.path:
    sys.path.insert(0, str(CONFIG_DIR))

# --- NEW: ensure backend/requirements is importable so `import utils` works ---
REQUIREMENTS_DIR = PROJECT_ROOT / "requirements"
if str(REQUIREMENTS_DIR) not in sys.path:
    sys.path.insert(0, str(REQUIREMENTS_DIR))

# Check if config.py exists
if not CONFIG_FILE.exists():
    print(f"Error: config.py not found in {CONFIG_DIR}. Please ensure config.py exists.")
    sys.exit(1)

# --- Mock injection for 'phi' if not installed (keeps existing behaviour) ---
try:
    import phi  # type: ignore
except ModuleNotFoundError:
    import types
    import logging

    # Create top-level phi module
    phi = types.ModuleType("phi")

    # --- phi.agent ---
    agent_mod = types.ModuleType("phi.agent")

    class RunResponse:
        def __init__(self, content=""):
            self.content = content

    class Agent:
        def __init__(self, model=None, markdown=False, tools=None):
            self.model = model
            self.markdown = markdown
            self.tools = tools or []
            logging.getLogger(__name__).info("Initialized mock Agent with model=%s", getattr(model, 'id', None))

        def run(self, prompt, images=None, **kwargs):
            # Basic mock behavior: if images are provided, indicate image processing; otherwise return prompt echo
            if images:
                content = f"[mock run] Processed {len(images)} image(s) with prompt: {str(prompt)[:200]}"
            else:
                content = f"[mock run] Prompt received: {str(prompt)[:200]}"
            return RunResponse(content=content)

    agent_mod.Agent = Agent
    agent_mod.RunResponse = RunResponse

    # --- phi.model.google ---
    model_pkg = types.ModuleType("phi.model")
    google_mod = types.ModuleType("phi.model.google")

    class Gemini:
        def __init__(self, id=None):
            self.id = id

        def __repr__(self):
            return f"<Mock Gemini id={self.id}>"

    google_mod.Gemini = Gemini

    # --- phi.tools.email ---
    tools_pkg = types.ModuleType("phi.tools")
    email_mod = types.ModuleType("phi.tools.email")

    class EmailTools:
        def __init__(self, receiver_email=None, sender_email=None, sender_name=None, sender_passkey=None):
            self.receiver_email = receiver_email
            self.sender_email = sender_email
            self.sender_name = sender_name
            self.sender_passkey = sender_passkey

        def __repr__(self):
            return f"<Mock EmailTools to={self.receiver_email} from={self.sender_email}>"

    email_mod.EmailTools = EmailTools

    # Attach submodules to phi package and register in sys.modules
    phi.agent = agent_mod
    phi.model = model_pkg
    phi.model.google = google_mod
    phi.tools = tools_pkg
    phi.tools.email = email_mod

    sys.modules["phi"] = phi
    sys.modules["phi.agent"] = agent_mod
    sys.modules["phi.model"] = model_pkg
    sys.modules["phi.model.google"] = google_mod
    sys.modules["phi.tools"] = tools_pkg
    sys.modules["phi.tools.email"] = email_mod

    print("Warning: 'phi' module not found. Injected comprehensive mock for phi.agent, phi.model.google, and phi.tools.email.")

# --- import app config & routes from entrypoint ---
try:
    from entrypoint.config import (
        APP_TITLE,
        APP_VERSION,
        CORS_ORIGINS,
        CORS_METHODS,
        CORS_HEADERS,
        GOOGLE_API_KEY,
        HOST,
        PORT
    )
    from entrypoint.routes import router
except ModuleNotFoundError as e:
    print(f"Error: {e}. Ensure all dependencies are installed and PYTHONPATH is set correctly.")
    sys.exit(1)

# Set Google API Key (if used elsewhere)
os.environ['GOOGLE_API_KEY'] = GOOGLE_API_KEY

# Initialize FastAPI app
app = FastAPI(title=APP_TITLE, version=APP_VERSION)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=CORS_METHODS,
    allow_headers=CORS_HEADERS,
)

# Include routers
app.include_router(router)

if __name__ == "__main__":
    import uvicorn
    try:
        uvicorn.run(app, host=HOST, port=PORT)
    except Exception as e:
        print(f"Failed to start the server: {e}")
        sys.exit(1)
