"""
django_app/notion_auth/views.py

Views for the Notion OAuth connection flow.
Includes views migrated from FastAPI: OAuthCallbackView, FetchNotionDataView,
GetStoredDocumentsView.
"""
import logging
import requests

from django.conf import settings
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import NotionConnection
from .serializers import (
    ConnectionValidationSerializer,
    ConnectionValidationResponseSerializer,
)

logger = logging.getLogger(__name__)

NANGO_API_BASE = "https://api.nango.dev"


# ── Existing views (unchanged) ────────────────────────────────────────────────

class NotionConnectView(APIView):
    """
    GET /auth/notion/connect

    1. Creates (or retrieves) a NotionConnection for the logged-in user.
    2. Calls Nango POST /connect/sessions to get a short-lived connectSessionToken.
    3. Returns the token + connection_id to the frontend.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        user = request.user

        connection, created = NotionConnection.objects.get_or_create(user=user)
        connection_id = connection.connection_id_str()

        nango_secret_key = getattr(settings, "NANGO_SECRET_KEY", "")
        provider_config_key = getattr(settings, "NANGO_PROVIDER_CONFIG_KEY", "notion")

        try:
            resp = requests.post(
                f"{NANGO_API_BASE}/connect/sessions",
                json={
                    "end_user": {
                        "id": str(user.pk),
                        "email": user.email or "",
                        "display_name": user.get_full_name() or user.username,
                    },
                    "allowed_integrations": [provider_config_key],
                },
                headers={
                    "Authorization": f"Bearer {nango_secret_key}",
                    "Content-Type": "application/json",
                },
                timeout=10,
            )
            resp.raise_for_status()
            connect_session_token = resp.json().get("data", {}).get("token", "")
        except requests.RequestException as exc:
            logger.error("Failed to create Nango connect session", extra={"error": str(exc)})
            return Response(
                {"detail": "Could not create Nango connect session. Check NANGO_SECRET_KEY."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        logger.info(
            "Nango connect session created",
            extra={"user_id": user.pk, "connection_id": connection_id, "created": created},
        )

        return Response(
            {
                "connect_session_token": connect_session_token,
                "connection_id": connection_id,
            },
            status=status.HTTP_200_OK,
        )


class ValidateConnectionView(APIView):
    """
    POST /auth/notion/validate-connection

    Internal endpoint kept for potential future use.
    No longer called by FastAPI — validation is now done via direct DB
    lookup inside OAuthCallbackView (same process).
    """

    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        provided_secret = request.headers.get("X-Internal-Secret", "")
        if provided_secret != settings.DJANGO_INTERNAL_SECRET:
            logger.warning("ValidateConnectionView: invalid internal secret")
            return Response({"detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)

        serializer = ConnectionValidationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        connection_id = serializer.validated_data["connection_id"]

        try:
            connection = NotionConnection.objects.select_related("user").get(
                connection_id=connection_id
            )
            logger.info(
                "Connection validated",
                extra={"connection_id": str(connection_id), "user_id": connection.user_id},
            )
            response_data = {"valid": True, "user_id": connection.user_id}
        except NotionConnection.DoesNotExist:
            logger.warning(
                "Connection validation failed — unknown connection_id",
                extra={"connection_id": str(connection_id)},
            )
            response_data = {"valid": False, "user_id": None}

        resp_serializer = ConnectionValidationResponseSerializer(data=response_data)
        resp_serializer.is_valid(raise_exception=True)
        return Response(resp_serializer.data, status=status.HTTP_200_OK)


class SaveNangoConnectionIdView(APIView):
    """
    POST /auth/notion/save-connection-id

    Called by the frontend after nango.auth() resolves with Nango's
    auto-assigned connectionId.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        import uuid as uuid_lib

        nango_connection_id = request.data.get("nango_connection_id", "")
        if not nango_connection_id:
            return Response(
                {"detail": "nango_connection_id is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            nango_uuid = uuid_lib.UUID(str(nango_connection_id))
        except ValueError:
            return Response(
                {"detail": "nango_connection_id must be a valid UUID."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        connection, _ = NotionConnection.objects.get_or_create(user=request.user)
        connection.connection_id = nango_uuid
        connection.save(update_fields=["connection_id"])

        logger.info(
            "Nango connection_id saved",
            extra={"user_id": request.user.pk, "connection_id": str(nango_uuid)},
        )
        return Response({"connection_id": str(nango_uuid)}, status=status.HTTP_200_OK)


# ── Migrated from FastAPI ─────────────────────────────────────────────────────

class OAuthCallbackView(APIView):
    """
    GET /oauth/callback?connection_id=<uuid>

    Called after the user completes the Notion OAuth flow via Nango.
    1. Validates the connection_id exists in Django's DB (direct lookup —
       no inter-service HTTP call needed since we're in the same process).
    2. Validates the Nango connection via a proxied Notion API call.
    3. Returns a safe, token-free response.

    The access token is NEVER retrieved or exposed.
    """

    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        from .serializers import OAuthCallbackResponseSerializer
        from .services.notion_service import NotionService
        from .utils.nango_client import NangoAuthError, NangoConnectionError

        connection_id = request.query_params.get("connection_id", "").strip()
        if not connection_id:
            return Response(
                {"detail": "connection_id query parameter is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ── Step 1: validate connection_id exists in Django DB ────────────────
        try:
            connection = NotionConnection.objects.select_related("user").get(
                connection_id=connection_id
            )
            logger.info(
                "Connection validated from DB",
                extra={"connection_id": connection_id, "user_id": connection.user_id},
            )
        except NotionConnection.DoesNotExist:
            logger.warning(
                "Unknown connection_id rejected at callback",
                extra={"connection_id": connection_id},
            )
            return Response(
                {"detail": f"connection_id '{connection_id}' is not registered."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # ── Step 2: validate via Nango proxy ──────────────────────────────────
        try:
            validation = NotionService().validate_token(connection_id)
        except (NangoAuthError, NangoConnectionError) as exc:
            logger.error(
                "Nango error during callback validation",
                extra={"connection_id": connection_id, "error": str(exc)},
            )
            return Response(
                {"detail": "Could not validate Notion connection via Nango."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        # ── Step 3: build safe response ───────────────────────────────────────
        if validation["valid"]:
            message = (
                "OAuth successful. Notion workspace has accessible data."
                if validation["has_data"]
                else "OAuth successful. Token is valid but no Notion data found "
                     "(check integration permissions)."
            )
        else:
            message = validation.get("error_detail") or "Token validation failed."

        data = {
            "connection_id": connection_id,
            "provider": "notion",
            "valid": validation["valid"],
            "has_data": validation["has_data"],
            "message": message,
            "error_code": validation.get("error_code"),
        }
        serializer = OAuthCallbackResponseSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class FetchNotionDataView(APIView):
    """
    GET /notion/fetch-notion-data?connection_id=<uuid>

    Flow:
      1. Fetch Notion pages via Nango proxy (no token handling).
      2. Upsert pages to Supabase (if configured — non-fatal if it fails).
      3. Return cleaned document list.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        from .serializers import FetchNotionDataResponseSerializer
        from .services.notion_service import NotionService
        from .services.supabase_service import SupabaseService
        from .utils.nango_client import NangoAuthError, NangoConnectionError

        connection_id = request.query_params.get("connection_id", "").strip()
        if not connection_id:
            return Response(
                {"detail": "connection_id query parameter is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ── Step 1: fetch pages from Notion via Nango proxy ───────────────────
        try:
            documents = NotionService().fetch_pages(connection_id)
        except (NangoAuthError, NangoConnectionError) as exc:
            logger.error(
                "Nango error while fetching Notion pages",
                extra={"connection_id": connection_id, "error": str(exc)},
            )
            return Response(
                {"detail": "Could not fetch Notion data via Nango. Check your connection."},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        except Exception as exc:
            logger.error(
                "Unexpected error fetching Notion pages",
                extra={"connection_id": connection_id, "error": str(exc)},
            )
            return Response(
                {"detail": "An unexpected error occurred while fetching Notion data."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # ── Step 2: upsert to Supabase (if configured) ────────────────────────
        stored_in_db = False
        if getattr(settings, "SUPABASE_URL", "") and getattr(settings, "SUPABASE_SERVICE_ROLE_KEY", ""):
            try:
                SupabaseService().upsert_documents(documents, connection_id)
                stored_in_db = True
            except Exception as exc:
                logger.error(
                    "Supabase upsert failed (non-fatal)",
                    extra={"connection_id": connection_id, "error": str(exc)},
                )
        else:
            logger.info(
                "Supabase not configured — skipping persistence",
                extra={"connection_id": connection_id},
            )

        logger.info(
            "fetch-notion-data complete",
            extra={
                "connection_id": connection_id,
                "document_count": len(documents),
                "stored_in_db": stored_in_db,
            },
        )

        data = {
            "connection_id": connection_id,
            "documents": documents,
            "total": len(documents),
            "stored_in_db": stored_in_db,
        }
        serializer = FetchNotionDataResponseSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class GetStoredDocumentsView(APIView):
    """
    GET /notion/documents?connection_id=<uuid>

    Returns previously synced Notion documents from Supabase for a given
    connection_id. Does NOT call the Notion API.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        from .serializers import FetchNotionDataResponseSerializer
        from .services.supabase_service import SupabaseService

        connection_id = request.query_params.get("connection_id", "").strip()
        if not connection_id:
            return Response(
                {"detail": "connection_id query parameter is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not getattr(settings, "SUPABASE_URL", "") or not getattr(settings, "SUPABASE_SERVICE_ROLE_KEY", ""):
            return Response(
                {"detail": "Supabase is not configured on this server."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        try:
            documents = SupabaseService().get_documents(connection_id)
        except Exception as exc:
            logger.error(
                "Error reading documents from Supabase",
                extra={"connection_id": connection_id, "error": str(exc)},
            )
            return Response(
                {"detail": "Could not retrieve documents from database."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        data = {
            "connection_id": connection_id,
            "documents": documents,
            "total": len(documents),
            "stored_in_db": True,
        }
        serializer = FetchNotionDataResponseSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
