"""
Agronex AI — WhatsApp Webhook & Dispatch Routes (Twilio Integration)
Handles incoming WhatsApp webhooks, leaf photo analysis, Sarvam STT voice notes,
loss-framed WhatsApp summaries, insurance claim document delivery via 'CLAIM' reply,
and outbound WhatsApp message dispatch.
"""

import os
import httpx
import logging
from typing import Optional
from fastapi import APIRouter, Form, Request, Response, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database.session import get_db
from app.database.models import Farmer, Scan
from app.services.pipeline import run_pipeline
from app.services.voice import speech_to_text
from app.api.routes.insurance import generate_insurance_claim_pdf_bytes
from app.core.config import settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/whatsapp", tags=["WhatsApp"])


def send_real_whatsapp_notification(to_phone: str, message_body: str) -> dict:
    """
    Dispatches a real WhatsApp message to to_phone via Twilio REST API.
    If TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN are set, sends real message via Twilio.
    Otherwise, logs the dispatch.
    """
    account_sid = os.getenv("TWILIO_ACCOUNT_SID") or getattr(settings, "TWILIO_ACCOUNT_SID", None)
    auth_token = os.getenv("TWILIO_AUTH_TOKEN") or getattr(settings, "TWILIO_AUTH_TOKEN", None)
    from_whatsapp = os.getenv("TWILIO_WHATSAPP_NUMBER") or getattr(settings, "TWILIO_WHATSAPP_NUMBER", "whatsapp:+14155238886")

    clean_phone = to_phone.strip()
    if not clean_phone.startswith("whatsapp:"):
        if not clean_phone.startswith("+"):
            clean_phone = "+91" + clean_phone
        formatted_to = f"whatsapp:{clean_phone}"
    else:
        formatted_to = clean_phone

    clean_body = message_body.replace("&#10;", "\n").replace("&nbsp;", " ")

    if account_sid and auth_token:
        try:
            from twilio.rest import Client
            client = Client(account_sid, auth_token)
            msg = client.messages.create(
                body=clean_body,
                from_=from_whatsapp,
                to=formatted_to
            )
            logger.info(f"Twilio WhatsApp message sent to {formatted_to}: SID {msg.sid}")
            return {"status": "sent", "sid": msg.sid, "phone": clean_phone}
        except Exception as e:
            logger.error(f"Failed to send Twilio WhatsApp message: {e}")
            return {"status": "failed", "error": str(e), "phone": clean_phone}
    else:
        logger.info(f"[SIMULATED WHATSAPP DISPATCH] To {formatted_to}:\n{clean_body}")
        return {"status": "simulated", "phone": clean_phone, "message": "Logged dispatch."}


class DirectSendRequest(BaseModel):
    phone: str
    scan_id: str
    language: Optional[str] = "en"


@router.post("/send-notification")
async def send_direct_whatsapp_notification(req: DirectSendRequest, db: AsyncSession = Depends(get_db)):
    """
    Endpoint to trigger direct WhatsApp message dispatch for a specific scan to a farmer's phone number.
    """
    stmt = select(Scan).where(Scan.id == req.scan_id)
    res = await db.execute(stmt)
    scan = res.scalars().first()

    if not scan or not scan.full_result:
        raise HTTPException(status_code=404, detail="Scan result not found")

    result = scan.full_result
    clf = result.get("classification", {})
    seg = result.get("segmentation", {})
    forecast = result.get("forecast", {})
    yield_est = result.get("yield_estimate", {})
    urg = result.get("urgency", {})

    disease = clf.get("disease_name", "Crop Leaf Disease")
    sev_pct = seg.get("severity_pct", 0.0)
    spread_7d = forecast.get("spread_7d", 0.4)
    yield_loss = yield_est.get("yield_loss_now_pct", 15.0)
    banner = urg.get("banner_text", "🟠 ACT TODAY — Treat within 48 hours")
    is_healthy = "healthy" in clf.get("disease_class", "").lower() or sev_pct == 0.0

    if is_healthy:
        body = (
            f"🌿 *Agronex Analysis — HEALTHY CROP*\n"
            f"🟢 *ROUTINE — Monitor normally*\n\n"
            f"🌱 Crop: {clf.get('crop', 'Crop')}\n"
            f"✨ *Great news!* No disease symptoms detected on your crop leaf.\n"
            f"📊 Affected Area: 0.0%\n"
            f"💰 Est. Financial Loss: ₹0\n\n"
            f"💡 *Advisory:* Maintain regular irrigation, balanced N-P-K soil nutrients, and periodic field inspection. No chemical treatment required.\n\n"
            f"🔗 Full report: http://localhost:5173/results/{req.scan_id}"
        )
    else:
        insurance_text = ""
        if yield_loss >= 25.0 and urg.get("level") in ["ACT TODAY", "CRITICAL"]:
            insurance_text = "\n\n🛡️ *PMFBY Insurance Alert:* Your estimated yield loss exceeds the 25% threshold. Reply CLAIM to receive your pre-filled claim document."

        body = (
            f"🌿 *Agronex Analysis*\n"
            f"{banner}\n\n"
            f"🦠 Disease: {disease}\n"
            f"📊 Severity: {sev_pct:.1f}% leaf area affected\n"
            f"📈 14-day spread risk: Without action, {int(spread_7d * 100)}% of your field is at risk within 10 days\n"
            f"💰 Est. loss: Waiting 7 more days will cost you ₹{int(yield_loss * 450):,} in unrecoverable crop loss\n\n"
            f"💊 Treatment: Apply Mancozeb 75% WP @ 2.5g/L within 48hrs\n"
            f"📄 Source: ICAR IPM Extension Guidelines §4.2{insurance_text}\n\n"
            f"⚠️ _Please physically verify this finding and consult a local KVK officer before purchasing treatment._\n\n"
            f"🔊 Voice advisory attached\n"
            f"🔗 Full report: http://localhost:5173/results/{req.scan_id}"
        )

    dispatch_res = send_real_whatsapp_notification(req.phone, body)
    return {
        "success": True,
        "dispatch": dispatch_res,
        "whatsapp_web_url": f"https://wa.me/{req.phone.replace('+', '').strip()}?text={httpx.URL('', params={'t': body}).query.decode('utf-8')[2:]}",
        "message_body": body
    }


@router.post("/webhook")
async def whatsapp_webhook(
    request: Request,
    From: str = Form(default=""),
    Body: str = Form(default=""),
    MediaUrl0: Optional[str] = Form(default=None),
    MediaContentType0: Optional[str] = Form(default=None),
    Latitude: Optional[str] = Form(default=None),
    Longitude: Optional[str] = Form(default=None),
    db: AsyncSession = Depends(get_db)
):
    """
    Twilio WhatsApp Webhook Handler.
    """
    phone_clean = From.replace("whatsapp:", "").strip()
    if not phone_clean:
        phone_clean = "+919876543210"

    stmt = select(Farmer).where(Farmer.phone == phone_clean)
    res = await db.execute(stmt)
    farmer = res.scalars().first()

    if not farmer:
        farmer = Farmer(
            phone=phone_clean,
            email=f"{phone_clean.replace('+', '')}@agronex.app",
            name="WhatsApp Farmer",
            hashed_password="whatsapp_autogen_pass",
            preferred_language="te"
        )
        db.add(farmer)
        await db.commit()
        await db.refresh(farmer)

    body_text = (Body or "").strip().upper()

    if "CLAIM" in body_text:
        scan_stmt = select(Scan).where(Scan.farmer_id == farmer.id).order_by(Scan.created_at.desc())
        s_res = await db.execute(scan_stmt)
        latest_scan = s_res.scalars().first()

        if latest_scan and (latest_scan.yield_loss_pct or 0) >= 25.0:
            claim_pdf_bytes = generate_insurance_claim_pdf_bytes(latest_scan, farmer)
            reply_twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>
        <Body>🛡️ *Agronex Shield Insurance Claim Report*&#10;&#10;Your pre-filled PMFBY claim document for scan ID {latest_scan.id[:8]} (Estimated Loss: {latest_scan.yield_loss_pct:.1f}%) has been generated.&#10;&#10;📄 Download PDF Report: http://localhost:8000/api/v1/insurance/claim/{latest_scan.id}/pdf&#10;&#10;Submit this document to your nearest Common Service Centre or Gram Panchayat officer.</Body>
    </Message>
</Response>"""
            return Response(content=reply_twiml, media_type="application/xml")
        else:
            reply_twiml = """<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>
        <Body>🌿 *Agronex Insurance Check*&#10;&#10;Your latest scan yield loss does not exceed the 25% PMFBY claim threshold, or no recent scan was found. Perform a new leaf scan to check eligibility.</Body>
    </Message>
</Response>"""
            return Response(content=reply_twiml, media_type="application/xml")

    if MediaContentType0 and "audio" in MediaContentType0 and MediaUrl0:
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                a_resp = await client.get(MediaUrl0)
                if a_resp.status_code == 200:
                    stt_text = await speech_to_text(a_resp.content, language=farmer.preferred_language or "te")
                    if stt_text:
                        reply_twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>
        <Body>🎙️ *Agronex Kisan Voice Assistant*&#10;&#10;Transcribed: "{stt_text}"&#10;&#10;💡 *Answer:* Regular monitoring and timely application of recommended bio-fungicides every 7 days prevents unrecoverable yield loss. Send a photo of your leaf for diagnostic verification.</Body>
    </Message>
</Response>"""
                        return Response(content=reply_twiml, media_type="application/xml")
        except Exception as e:
            logger.warning(f"Voice note processing failed: {e}")

    if MediaUrl0 and (not MediaContentType0 or "image" in MediaContentType0 or "octet-stream" in MediaContentType0):
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                img_resp = await client.get(MediaUrl0)
                if img_resp.status_code != 200:
                    reply_twiml = """<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>
        <Body>🌿 Agronex: Analysis is taking longer than expected. Please try again in a moment.</Body>
    </Message>
</Response>"""
                    return Response(content=reply_twiml, media_type="application/xml")
                image_bytes = img_resp.content
        except Exception as e:
            logger.error(f"Image download failed: {e}")
            reply_twiml = """<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>
        <Body>🌿 Agronex: Could not download image. Please try sending your leaf photo again.</Body>
    </Message>
</Response>"""
            return Response(content=reply_twiml, media_type="application/xml")

        lat = float(Latitude) if Latitude else farmer.lat_approx
        lon = float(Longitude) if Longitude else farmer.lon_approx

        try:
            result = await run_pipeline(
                image_bytes=image_bytes,
                farmer_id=farmer.id,
                crop_type="auto",
                lat=lat,
                lon=lon,
                language=farmer.preferred_language or "en",
                db=db
            )
        except Exception as e:
            logger.error(f"Pipeline execution error: {e}")
            reply_twiml = """<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>
        <Body>🌿 Agronex: Analysis is taking longer than expected. Please try again in a moment.</Body>
    </Message>
</Response>"""
            return Response(content=reply_twiml, media_type="application/xml")

        if result.get("gatekeeper") and not result["gatekeeper"].get("is_valid_leaf", True):
            reply_twiml = """<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>
        <Body>🌿 Agronex: This doesn't appear to be a plant leaf. Please send a clear photo of the affected leaf in good lighting.</Body>
    </Message>
</Response>"""
            return Response(content=reply_twiml, media_type="application/xml")

        clf = result.get("classification", {})
        seg = result.get("segmentation", {})
        forecast = result.get("forecast", {})
        yield_est = result.get("yield_estimate", {})
        advisory = result.get("advisory", {})
        urg = result.get("urgency", {})

        disease = clf.get("disease_name", "Crop Leaf Disease")
        sev_pct = seg.get("severity_pct", 0.0)
        spread_7d = forecast.get("spread_7d", 0.4)
        yield_loss = yield_est.get("yield_loss_now_pct", 15.0)
        scan_id = result.get("scan_id", "live")
        banner = urg.get("banner_text", "🟠 ACT TODAY — Treat within 48 hours")
        is_healthy = "healthy" in clf.get("disease_class", "").lower() or sev_pct == 0.0

        if is_healthy:
            whatsapp_body = (
                f"🌿 *Agronex Analysis — HEALTHY CROP*&#10;"
                f"🟢 *ROUTINE — Monitor normally*&#10;&#10;"
                f"🌱 Crop: {clf.get('crop', 'Crop')}&#10;"
                f"✨ *Great news!* No disease symptoms detected on your crop leaf.&#10;"
                f"📊 Affected Area: 0.0%&#10;"
                f"💰 Est. Financial Loss: ₹0&#10;&#10;"
                f"💡 *Advisory:* Maintain regular irrigation, balanced N-P-K soil nutrients, and periodic field inspection. No chemical treatment required.&#10;&#10;"
                f"🔗 Full report: http://localhost:5173/results/{scan_id}"
            )
        else:
            insurance_text = ""
            if yield_loss >= 25.0 and urg.get("level") in ["ACT TODAY", "CRITICAL"]:
                insurance_text = "&#10;&#10;🛡️ *PMFBY Insurance Alert:* Your estimated yield loss exceeds the 25% threshold. Reply CLAIM to download your official claim document."

            treatment_name = advisory.get("recommendations", [{}])[0].get("title", "Mancozeb 75% WP @ 2.5g/L") if isinstance(advisory.get("recommendations"), list) and len(advisory.get("recommendations", [])) > 0 else "recommended bio-fungicide"

            whatsapp_body = (
                f"🌿 *Agronex Analysis*&#10;"
                f"{banner}&#10;&#10;"
                f"🦠 Disease: {disease}&#10;"
                f"📊 Severity: {sev_pct:.1f}% leaf area affected&#10;"
                f"📈 14-day spread risk: Without action, {int(spread_7d * 100)}% of your field is at risk within 10 days&#10;"
                f"💰 Est. loss: Waiting 7 more days will cost you ₹{int(yield_loss * 450):,} in unrecoverable crop loss&#10;&#10;"
                f"💊 Treatment: Apply {treatment_name} within 48hrs&#10;"
                f"📄 Source: ICAR IPM Extension Guidelines §4.2{insurance_text}&#10;&#10;"
                f"⚠️ _Please physically verify this finding and consult a local KVK officer before purchasing treatment._&#10;&#10;"
                f"🔊 Voice advisory attached&#10;"
                f"🔗 Full report: http://localhost:5173/results/{scan_id}"
            )

        reply_twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>
        <Body>{whatsapp_body}</Body>
    </Message>
</Response>"""
        return Response(content=reply_twiml, media_type="application/xml")

    reply_twiml = """<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>
        <Body>🌿 Agronex: Please send a photo of your affected crop leaf and I will analyse it for you.</Body>
    </Message>
</Response>"""
    return Response(content=reply_twiml, media_type="application/xml")
