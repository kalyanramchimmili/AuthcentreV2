from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from .models import Users
from .jwt_utils import decode_access_token


class jwt_authentication(BaseAuthentication):
    def authenticate(self, request):
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return None

        try:
            prefix, token = auth_header.split( )
        except ValueError:
            raise AuthenticationFailed("Invalid Authorization Header")

        if prefix.lower() != "bearer":
            raise AuthenticationFailed("Invalid Authorization Header")

        try:
            decoded_token_payload = decode_access_token(token)
        except Exception:
            raise AuthenticationFailed("Invalid Authorization Header")

        try:
            user = Users.objects.get(UID=decoded_token_payload["uid"])
        except Exception:
            raise AuthenticationFailed("Invalid Authorization Header")

        return user, token
