from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from routes.websocket_main import router as websocket_router
from fastapi.middleware.cors import CORSMiddleware

# Expose Swagger/OpenAPI explicitly
app = FastAPI(
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.include_router(websocket_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "*",
    ],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def index():
    with open("test_test.html", "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "FastAPI AI Service"}
