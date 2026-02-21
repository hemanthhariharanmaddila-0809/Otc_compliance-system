from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import secrets
import httpx
from config import settings
from database import (
    validate_lei, 
    get_entity_info,
    create_pending_trade,
    get_incoming_trades,
    get_outgoing_trades,
    get_confirmed_trades,
    accept_trade,
    reject_trade,
    update_trade_with_rbi_response,
    get_pending_count
)
from models import TradeInitiate, TradeAccept, TradeReject, TradeResponse
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(debug=settings.debug)
templates = Jinja2Templates(directory="templates")

sessions = {}


def get_session_lei(request: Request):
    """Get LEI from session cookie"""
    session_token = request.cookies.get("session")
    if not session_token or session_token not in sessions:
        return None
    return sessions[session_token]["lei"]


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
    
    # Get entity info
    entity = get_entity_info(lei)
    
    session_token = secrets.token_urlsafe(32)
    sessions[session_token] = {
        "lei": lei,
        "entity_name": entity["legal_name"] if entity else "Unknown"
    }
    logger.info(f"Login successful for LEI: {lei}, session: {session_token}")
    response = RedirectResponse(url="/dashboard", status_code=302)
    response.set_cookie(
        key="session", 
        value=session_token, 
        httponly=True, 
        max_age=3600,
        path="/",
        samesite="lax"
    )
    return response


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    session_token = request.cookies.get("session")
    logger.info(f"Dashboard access with session: {session_token}")
    
    if not session_token or session_token not in sessions:
        logger.warning(f"Invalid session: {session_token}")
        return RedirectResponse(url="/")
    
    lei = sessions[session_token]["lei"]
    entity_name = sessions[session_token].get("entity_name", "Unknown")
    logger.info(f"Rendering dashboard for LEI: {lei}")
    
    # Get counts for badges
    incoming_count = get_pending_count(lei)
    outgoing_trades = get_outgoing_trades(lei)
    incoming_trades = get_incoming_trades(lei)
    confirmed_trades = get_confirmed_trades(lei)
    
    return templates.TemplateResponse(
        "bank_dashboard.html", 
        {
            "request": request, 
            "lei": lei,
            "entity_name": entity_name,
            "incoming_count": incoming_count,
            "outgoing_trades": outgoing_trades,
            "incoming_trades": incoming_trades,
            "confirmed_trades": confirmed_trades
        }
    )


@app.post("/api/initiate-trade")
async def initiate_trade(trade: TradeInitiate, request: Request):
    """Initiate a new trade request - creates PENDING trade"""
    lei = get_session_lei(request)
    if not lei:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    logger.info(f"Trade initiation received: {trade}")
    
    # Validate counterparty LEI
    if not validate_lei(trade.counterparty_lei):
        raise HTTPException(status_code=400, detail="Counterparty LEI is invalid")
    
    # Create pending trade
    trade_data = {
        "initiator_lei": lei,
        "counterparty_lei": trade.counterparty_lei,
        "asset_class": trade.asset_class,
        "amount": trade.amount,
        "is_cleared": trade.is_cleared,
        "platform": trade.platform,
        "is_cross_border": trade.is_cross_border,
        "role": trade.role
    }
    
    result = create_pending_trade(trade_data)
    
    logger.info(f"Trade initiated: {result['trade_uuid']}")
    
    return {
        "success": True,
        "message": "Trade initiated successfully. Waiting for counterparty acceptance.",
        "trade": result
    }


@app.get("/api/incoming-trades")
async def api_get_incoming_trades(request: Request):
    """Get incoming pending trades for the logged-in bank"""
    lei = get_session_lei(request)
    if not lei:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    trades = get_incoming_trades(lei)
    return {"success": True, "trades": trades}


@app.get("/api/outgoing-trades")
async def api_get_outgoing_trades(request: Request):
    """Get outgoing trades initiated by the logged-in bank"""
    lei = get_session_lei(request)
    if not lei:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    trades = get_outgoing_trades(lei)
    return {"success": True, "trades": trades}


@app.get("/api/confirmed-trades")
async def api_get_confirmed_trades(request: Request):
    """Get confirmed trades for the logged-in bank"""
    lei = get_session_lei(request)
    if not lei:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    trades = get_confirmed_trades(lei)
    return {"success": True, "trades": trades}


@app.post("/api/accept-trade")
async def api_accept_trade(accept_data: TradeAccept, request: Request):
    """Accept a trade - sends to RBI for UTI generation"""
    lei = get_session_lei(request)
    if not lei:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    logger.info(f"Accepting trade: {accept_data.trade_uuid}")
    
    # Accept the trade locally
    trade = accept_trade(accept_data.trade_uuid, lei)
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found or already processed")
    
    # Now send to RBI for UTI generation using proper flow
    try:
        # First initiate/register the trade with RBI
        initiate_payload = {
            "bank_a_lei": trade["initiator_lei"],
            "bank_b_lei": trade["counterparty_lei"],
            "asset_class": trade["asset_class"],
            "is_cleared": bool(trade["is_cleared"]),
            "platform": trade["platform"],
            "is_cross_border": bool(trade["is_cross_border"]),
            "role": trade["role"],
            "initiated_by": trade["initiator_lei"]
        }
        
        async with httpx.AsyncClient() as client:
            # Step 1: Initiate the trade with RBI
            init_resp = await client.post(
                f"{settings.rbi_api_url}/api/initiate-trade",
                json=initiate_payload,
                timeout=15.0
            )
            init_resp.raise_for_status()
            init_result = init_resp.json()
            
            trade_id = init_result.get("trade_id")
            logger.info(f"Trade initiated in RBI: {trade_id}")
            
            # Step 2: Confirm the trade to generate UTI
            confirm_payload = {
                "trade_id": trade_id,
                "confirming_lei": lei
            }
            
            confirm_resp = await client.post(
                f"{settings.rbi_api_url}/api/confirm-trade",
                json=confirm_payload,
                timeout=15.0
            )
            confirm_resp.raise_for_status()
            rbi_response = confirm_resp.json()
            
            logger.info(f"RBI confirmation response: {rbi_response}")
            
            # Update trade with RBI response
            uti = rbi_response.get("uti", "")
            update_trade_with_rbi_response(accept_data.trade_uuid, uti, rbi_response)
            
            return {
                "success": True,
                "message": "Trade accepted and UTI generated successfully",
                "trade": {
                    **trade,
                    "uti": uti,
                    "generator": rbi_response.get("generator", "")
                },
                "rbi_response": rbi_response
            }
    except httpx.HTTPError as e:
        logger.error(f"Error calling RBI: {e}")
        # Still return success for the acceptance, RBI will be retried
        return {
            "success": True,
            "message": "Trade accepted. RBI processing pending.",
            "trade": trade
        }


@app.post("/api/reject-trade")
async def api_reject_trade(reject_data: TradeReject, request: Request):
    """Reject a trade"""
    lei = get_session_lei(request)
    if not lei:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    logger.info(f"Rejecting trade: {reject_data.trade_uuid}")
    
    trade = reject_trade(reject_data.trade_uuid, lei)
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found or already processed")
    
    return {
        "success": True,
        "message": "Trade rejected successfully",
        "trade": trade
    }


@app.get("/api/pending-count")
async def api_pending_count(request: Request):
    """Get count of pending incoming trades"""
    lei = get_session_lei(request)
    if not lei:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    count = get_pending_count(lei)
    return {"success": True, "count": count}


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
