import logging

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import Settings, get_settings
from app.models import ContactMessage, ContactResponse
from app.security import InMemoryRateLimiter, get_client_ip
from app.services.email_service import (
    EmailConfigurationError,
    EmailDeliveryError,
    send_contact_email,
)

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()
    rate_limiter = InMemoryRateLimiter(
        max_requests=settings.rate_limit_max_requests,
        window_seconds=settings.rate_limit_window_seconds,
    )

    app = FastAPI(
        title=settings.app_name,
        version="2.1.0",
        description="Hardened Python FastAPI backend powering the portfolio contact service.",
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url="/redoc" if settings.docs_enabled else None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Accept"],
    )

    @app.middleware("http")
    async def security_and_size_middleware(request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                if int(content_length) > settings.max_request_bytes:
                    return JSONResponse(
                        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                        content={"detail": "Request payload is too large."},
                    )
            except ValueError:
                return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={"detail": "Invalid Content-Length header."},
                )

        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Cache-Control"] = "no-store"
        if settings.environment.lower() == "production":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )
        return response

    @app.api_route("/", methods=["GET", "HEAD"], tags=["health"])
    async def root():
        return {"service": settings.app_name, "status": "ok", "runtime": "python-fastapi"}

    @app.get("/health", tags=["health"])
    async def health():
        return {"status": "UP"}

    @app.post("/api/contact", response_model=ContactResponse, tags=["contact"])
    async def handle_contact_message(
        request: Request,
        msg: ContactMessage,
        cfg: Settings = Depends(get_settings),
    ) -> ContactResponse:
        client_ip = get_client_ip(request)
        allowed, retry_after = rate_limiter.check(client_ip)
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please wait a moment and try again.",
                headers={"Retry-After": str(retry_after)},
            )

        # Honeypot triggered: silently accept without sending email
        if msg.website:
            logger.info("Honeypot triggered from %s", client_ip)
            return ContactResponse(status="ok", message="Message Sent!")

        try:
            await send_contact_email(cfg, msg.name, msg.email, msg.message)
        except EmailConfigurationError:
            logger.error("Email service is missing required environment variables.")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Email service is temporarily unavailable.",
            )
        except EmailDeliveryError as exc:
            logger.error("Email delivery failed: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to deliver message. Please try again later.",
            )
        except Exception:
            logger.exception("Unexpected error while sending contact email")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An unexpected error occurred.",
            )

        return ContactResponse(status="ok", message="Message Sent!")

    return app


app = create_app()
