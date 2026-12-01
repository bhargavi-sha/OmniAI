import os
from pathlib import Path
from dotenv import load_dotenv

# Load project-local settings before importing Config, which reads os.environ.
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from backend.app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("OMNIAI_PORT", "5000")), debug=False)
