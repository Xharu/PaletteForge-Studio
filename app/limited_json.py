"""Keep the historical prediction request bounded before model validation."""

from anyio import fail_after
from fastapi import Request
from fastapi.routing import APIRoute
from starlette.requests import ClientDisconnect

from app.api_errors import ApiError

PREDICTION_BODY_BYTES = 4096


class LimitedPredictionRoute(APIRoute):
    def get_route_handler(self):
        original = super().get_route_handler()

        async def handle(request: Request):
            length = request.headers.get("content-length")
            if length is not None:
                if len(length) > 20 or not length.isascii() or not length.isdecimal():
                    raise ApiError(422, "INVALID_INPUT", "La longitud de la solicitud no es válida.")
                if int(length) > PREDICTION_BODY_BYTES:
                    raise ApiError(413, "PREDICTION_BODY_TOO_LARGE", "La solicitud de inferencia supera 4096 bytes.")
            body = bytearray()
            try:
                with fail_after(5):
                    async for chunk in request.stream():
                        if len(body) + len(chunk) > PREDICTION_BODY_BYTES:
                            raise ApiError(413, "PREDICTION_BODY_TOO_LARGE", "La solicitud de inferencia supera 4096 bytes.")
                        body.extend(chunk)
            except TimeoutError:
                raise ApiError(503, "PREDICTION_UPLOAD_TIMEOUT", "Se agotó el tiempo de lectura.") from None
            except ClientDisconnect:
                raise ApiError(422, "INVALID_INPUT", "La solicitud de inferencia quedó incompleta.") from None

            sent = False

            async def replay():
                nonlocal sent
                if sent:
                    return await request.receive()
                sent = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}

            return await original(Request(request.scope, receive=replay))

        return handle
