import os

# Set before any src module reads its configuration
for key, value in {
    "DB_USER": "postgres",
    "DB_PASSWORD": "postgres",
    "DB_HOST": "localhost",
    "DB_PORT": "5432",
    "DB_NAME": "job_ai_agent",
    "AUTH_ENABLED": "false",
}.items():
    os.environ.setdefault(key, value)
