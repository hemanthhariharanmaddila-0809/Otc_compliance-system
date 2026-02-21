from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import secrets
import httpx
from config import settings
from database import validate_lei
from models import TradeSubmit
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(debug=settings.debug)
templates = Jinja2Templates(directory="templates")

sessions = {}

@app.get("/", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("bank_login.html", {"request": request})

@app.post("/login")
async def login(request: Request, lei: str = Form(...)):
    logger.info(f"Login attempt with LEI: {lei}")
    if not validate_lei(lei):
        logger.warning(f"Invalid LEI: {lei}")
        return templates.TemplateResponse("bank_login.html", {
            "request": request,
            "error": "LEI not found or not ISSUED"
        })
    session_token = secrets.token_urlsafe(32)
    sessions[session_token] = {"lei": lei}
    logger.info(f"Login successful for LEI: {lei}, session: {session_token}")
    response = RedirectResponse(url="/dashboard", status_code=302)
    response.set_cookie(key="session", value=session_token, httponly=True, max_age=3600)
    return response

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    session_token = request.cookies.get("session")
    logger.info(f"Dashboard access with session: {session_token}")
    
    if not session_token or session_token not in sessions:
        logger.warning(f"Invalid session: {session_token}")
        return RedirectResponse(url="/")
    
    lei = sessions[session_token]["lei"]
    logger.info(f"Rendering dashboard for LEI: {lei}")
    
    # Pass lei as a simple string to avoid any template issues
    return templates.TemplateResponse(
        "bank_dashboard.html", 
        {
            "request": request, 
            "lei": lei
        }
    )

@app.post("/api/submit-trade")
async def submit_trade(trade: TradeSubmit, request: Request):
    logger.info(f"Trade submission received: {trade}")
    
    # Verify session
    session_token = request.cookies.get("session")
    if not session_token or session_token not in sessions:
        logger.error(f"Unauthorized trade attempt - no valid session")
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    logger.info(f"Forwarding trade to RBI server at: {settings.rbi_api_url}/api/process-trade")
    
    # Forward to RBI server
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(
                f"{settings.rbi_api_url}/api/process-trade",
                json=trade.dict(), 
                timeout=10.0
            )
            logger.info(f"RBI server response status: {resp.status_code}")
            logger.info(f"RBI server response body: {resp.text}")
            resp.raise_for_status()
            return resp.json()
        except httpx.ConnectError as e:
            logger.error(f"Connection error to RBI server: {str(e)}")
            raise HTTPException(status_code=503, detail=f"Cannot connect to RBI server: {str(e)}")
        except httpx.TimeoutException as e:
            logger.error(f"Timeout connecting to RBI server: {str(e)}")
            raise HTTPException(status_code=504, detail=f"RBI server timeout: {str(e)}")
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error from RBI server: {e.response.status_code} - {e.response.text}")
            raise HTTPException(status_code=e.response.status_code, detail=e.response.text)
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")

@app.get("/logout")
async def logout(request: Request):
    session_token = request.cookies.get("session")
    if session_token in sessions:
        del sessions[session_token]
        logger.info(f"Session ended: {session_token}")
    response = RedirectResponse(url="/")
    response.delete_cookie("session")
    return response

@app.get("/api/health")
async def health():
    return {"status": "ok"}
