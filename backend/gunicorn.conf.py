"""Gunicorn production configuration.

Render sets the $PORT environment variable; Gunicorn binds to it.
Workers are intentionally kept at 2 to fit within the free-tier memory budget.
"""

import os

bind = f"0.0.0.0:{os.environ.get('PORT', '8000')}"
workers = 2
worker_class = "sync"
# Forward Django's timeout to gunicorn; long Cloudinary uploads need headroom.
timeout = 120
accesslog = "-"   # stdout so Render's log stream captures requests
errorlog  = "-"
