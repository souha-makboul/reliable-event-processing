
from fastapi import FastAPI

app = FastAPI(
    title="Reliable Event Processing Platform",
    description="A platform for reliable asynchronous event processing and workflow orchestration.",
    version="0.1.0",
)


@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "service": "event-processing-platform",
    }
