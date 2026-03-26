"""
django_app/notion_auth/views.py

Views for the Notion OAuth connection flow.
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


class NotionConnectView(APIView):
    """
    GET /auth/notion/connect

    1. Creates (or retrieves) a NotionConnection for the logged-in user.
    2. Calls Nango POST /connect/sessions to get a short-lived connectSessionToken.
    3. Returns the token + connection_id to the frontend.

    The frontend uses the connectSessionToken to initialise the Nango SDK
    and call nango.auth('notion'), which opens Notion's OAuth popup directly.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        user = request.user

        # Step 1: get or create connection record
        connection, created = NotionConnection.objects.get_or_create(user=user)
        connection_id = connection.connection_id_str()

        nango_secret_key = getattr(settings, "NANGO_SECRET_KEY", "")
        provider_config_key = getattr(settings, "NANGO_PROVIDER_CONFIG_KEY", "notion")

        # Step 2: create a Nango Connect Session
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

    Internal endpoint called by FastAPI to verify that a connection_id
    belongs to a real user in Django.

    ⚠️  This endpoint is NOT for public use. Protect with the shared
        internal secret (X-Internal-Secret header).

    Request body:
        { "connection_id": "<uuid>" }

    Response:
        { "valid": true, "user_id": 42 }
        { "valid": false, "user_id": null }
    """

    permission_classes = [AllowAny]  # Auth handled via shared-secret header below

    def post(self, request: Request) -> Response:
        # ── Shared-secret gate ────────────────────────────────────────────────
        provided_secret = request.headers.get("X-Internal-Secret", "")
        if provided_secret != settings.DJANGO_INTERNAL_SECRET:
            logger.warning("ValidateConnectionView: invalid internal secret")
            return Response({"detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)

        # ── Validate input ────────────────────────────────────────────────────
        serializer = ConnectionValidationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        connection_id = serializer.validated_data["connection_id"]

        # ── Lookup ────────────────────────────────────────────────────────────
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
    auto-assigned connectionId. Saves it as the user's connection_id
    in NotionConnection so FastAPI can use it for proxy calls.

    Request body: { "nango_connection_id": "<uuid>" }
    Response:     { "connection_id": "<uuid>" }
    """

    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        import uuid as uuid_lib

        nango_connection_id = request.data.get("nango_connection_id", "")
        if not nango_connection_id:
            return Response({"detail": "nango_connection_id is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            nango_uuid = uuid_lib.UUID(str(nango_connection_id))
        except ValueError:
            return Response({"detail": "nango_connection_id must be a valid UUID."}, status=status.HTTP_400_BAD_REQUEST)

        connection, _ = NotionConnection.objects.get_or_create(user=request.user)
        connection.connection_id = nango_uuid
        connection.save(update_fields=["connection_id"])

        logger.info(
            "Nango connection_id saved",
            extra={"user_id": request.user.pk, "connection_id": str(nango_uuid)},
        )
        return Response({"connection_id": str(nango_uuid)}, status=status.HTTP_200_OK)
