import os

from dotenv import load_dotenv

# Load environment variables from the project's .env file.
load_dotenv()


class Settings:
    # PostgreSQL connection URL.
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")

    # RabbitMQ connection URL.
    # The default is intended for our local Docker development setup.
    RABBITMQ_URL: str = os.getenv(
        "RABBITMQ_URL",
        "",
    )


# Create one settings instance for the application.
settings = Settings()
