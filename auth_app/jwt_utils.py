import uuid
from datetime import timezone

import jwt
import datetime
from django.conf import settings


def generate_refresh_token():
    return str(uuid.uuid4())


def generate_access_token(user):
    try:
        payload = {
            "uid": user.UID,
            "email": user.email,
            "role": user.role,
            "exp": datetime.datetime.now(tz=timezone.utc) + datetime.timedelta(seconds=int(settings.JWT_ACCESS_EXP)),
            "iat": datetime.datetime.now(tz=timezone.utc),
        }
        token = jwt.encode(payload, settings.JWT_SECRET, algorithm='HS256')
        return token
    except Exception as e:
        raise Exception(f"Error in generating jwt token {str(e)}")


def decode_access_token(token):
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        raise jwt.ExpiredSignatureError("Token expired")

    except jwt.InvalidTokenError:
        raise jwt.InvalidTokenError("Invalid Token")

    except Exception as e:
        raise Exception(f"Error in decoding token {str(e)}")
