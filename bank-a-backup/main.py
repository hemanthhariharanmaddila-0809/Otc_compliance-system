from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import secrets
import httpx
from config import settings
from database import validate_lei
from models import TradeSubmit

app = FastAPI(debug=settings.debug)
templates = Jinja2Templates(directory="templates")

sessions = {}

@app.get("/", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("bank_login.html", {"request": request})

@app.post("/login")
async def login(request: Request, lei: str = Form(...)):
    if not validate_lei(lei):
        return templates.TemplateResponse("bank_login.html", {
            "request": request,
            "error": "LEI not found or not ISSUED"
        })
    session_token = secrets.token_urlsafe(32)
    sessions[session_token] = {"lei": lei}
    response = RedirectResponse(url="/dashboard", status_code=302)
    response.set_cookie(key="session", value=session_token, httponly=True, max_age=3600)
    return response

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    session_token = request.cookies.get("session")
    if not session_token or session_token not in sessions:
        return RedirectResponse(url="/")
    return templates.TemplateResponse("bank_dashboard.html", {
        "request": request,
        "lei": sessions[session_token]["lei"]
    })

@app.post("/api/submit-trade")
async def submit_trade(trade: TradeSubmit, request: Request):
    session_token = request.cookies.get("session")
    if not session_token or session_token not in sessions:
        raise HTTPException(status_code=401, detail="Not authenticated")
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(f"{settings.rbi_api_url}/api/process-trade",
                                      json=trade.dict(), timeout=10.0)
            resp.raise_for_status()
            return resp.json()
        except httpx.RequestError as e:
            raise HTTPException(status_code=503, detail=f"RBI server unreachable: {str(e)}")
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail=e.response.text)

@app.get("/logout")
async def logout(request: Request):
    session_token = request.cookies.get("session")
    if session_token in sessions:
        del sessions[session_token]
    response = RedirectResponse(url="/")
    response.delete_cookie("session")
    return response

@app.get("/api/health")
async def health():
    return {"status": "ok"}
