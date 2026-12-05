"""Application settings. Secrets are never stored here; they come from the environment."""

import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ATTACHMENTS_DIR = os.path.join(BASE_DIR, "attachments")
