import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, RedirectResponse
from app.config import STATIC_DIR, BASE_DIR
from app.database import engine, Base, SessionLocal
from app.models import User
from app.seeders.seed_database import seed
from app.routes import (
    home_router, auth_router, customer_router, provider_router, admin_router, api_router
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Ensure tables exist and seed if database is new
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        user_count = db.query(User).count()
        if user_count == 0:
            print("[STARTUP] Auto-seeding initial database...")
            seed(db)
    finally:
        db.close()
    yield

app = FastAPI(
    title="AnySolution - On-Demand Home Services & Repairs Platform",
    description="Full-stack Python & FastAPI platform for on-demand home services, certified technicians, and INR payment tracking.",
    version="1.0.0",
    lifespan=lifespan
)

# Mount static files (CSS, JS, Images, Uploads)
STATIC_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Include Web & API Routers
app.include_router(home_router)
app.include_router(auth_router)
app.include_router(customer_router)
app.include_router(provider_router)
app.include_router(admin_router)
app.include_router(api_router)

# Custom 404 handler
@app.exception_handler(404)
async def custom_404_handler(request: Request, exc):
    return HTMLResponse(
        """
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <title>Page Not Found - AnySolution</title>
            <script src="https://cdn.tailwindcss.com"></script>
            <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">
        </head>
        <body class="bg-slate-900 text-white min-h-screen flex items-center justify-center p-6 text-center">
            <div class="max-w-md space-y-4">
                <div class="text-6xl font-black text-blue-500">404</div>
                <h1 class="text-2xl font-bold">Page or Service Not Found</h1>
                <p class="text-xs text-slate-400">The requested URL was not found on AnySolution.</p>
                <div class="pt-2">
                    <a href="/" class="inline-block bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs px-6 py-2.5 rounded-xl">Back to Homepage &rarr;</a>
                </div>
            </div>
        </body>
        </html>
        """,
        status_code=404
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
