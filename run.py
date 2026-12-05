"""Start the development server: python run.py

Debug mode is off unless FLASK_DEBUG=1. The server listens on localhost only.
"""

import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", host="127.0.0.1")
