from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth.hashers import make_password, check_password
from django.conf import settings
from django.shortcuts import render

from .auth_middleware import jwt_authentication
from .serializers import signupSerializer, loginSerializer, passwordResetSerializer
from .models import Users, refreshTokens
from .jwt_utils import generate_access_token, generate_refresh_token

import datetime
import hashlib
import uuid
from datetime import timezone


def home(request):
    return render(request, 'auth_app/index.html')


def dashboard(request):
    return render(request, 'auth_app/dashboard.html')


class SIGNUP(APIView):

    @staticmethod
    def post(request):
        serializer = signupSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data

        if Users.objects.filter(email=data["email"]).exists():
            return Response(
                status=status.HTTP_400_BAD_REQUEST,
                data={"message": "Email already registered"}
            )

        Users.objects.create(
            email=data["email"],
            password_hash=make_password(data["password"]),
            Fname=data["fname"],
            Lname=data["lname"],
            UID=str(uuid.uuid4()),
            role="readonly"
        )

        return Response(
            {"message": "User created successfully"},
            status=status.HTTP_201_CREATED,
        )


class LOGIN(APIView):

    @staticmethod
    def post(request):
        serializer = loginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        data = serializer.validated_data

        email = data["email"]
        password = data["password"]

        try:
            user = Users.objects.get(email=email)
        except Users.DoesNotExist:
            return Response(
                {"message": "Invalid credentials"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        if not user.password_hash or not check_password(password, user.password_hash):
            return Response(
                {"message": "Invalid credentials"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        access_token = generate_access_token(user)
        refresh_token = generate_refresh_token()
        refresh_token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()

        refreshTokens.objects.create(
            UID_Users=user,
            refresh_token_hash=refresh_token_hash,
            expires_at=datetime.datetime.now(tz=timezone.utc) + datetime.timedelta(
                seconds=int(settings.JWT_REFRESH_EXP))
        )

        user.last_login = datetime.datetime.now(tz=timezone.utc)
        user.save()

        response = Response({"access_token": access_token})
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            secure=False,  # make it true for https
            samesite="Strict",
            max_age=int(settings.JWT_REFRESH_EXP),
        )

        return response


class LOGOUT(APIView):
    authentication_classes = [jwt_authentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.COOKIES.get("refresh_token")
        if not refresh_token:
            return Response(
                {"message": "Token is invalid"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        try:
            refresh_token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
            refresh_token_user = refreshTokens.objects.get(refresh_token_hash=refresh_token_hash)
            refresh_token_user.delete()

            response = Response({"message": "Successfully logged out"})
            response.delete_cookie(key="refresh_token")
            return response

        except Exception:
            return Response(
                {"message": "Failed to logout"},
                status=status.HTTP_401_UNAUTHORIZED
            )


class REFRESH(APIView):

    def post(self, request):
        refresh_token = request.COOKIES.get("refresh_token")
        if not refresh_token:
            return Response(
                {"message": "Token is invalid"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Delete expired tokens from table
            refreshTokens.objects.filter(expires_at__lt=datetime.datetime.now(tz=timezone.utc)).delete()

            refresh_token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
            refresh_token_user = refreshTokens.objects.get(refresh_token_hash=refresh_token_hash)

            if refresh_token_user.expires_at < datetime.datetime.now(tz=timezone.utc):
                return Response(
                    {"message": "Token is expired"},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            user = refresh_token_user.UID_Users
            new_access_token = generate_access_token(user)

            new_refresh_token = generate_refresh_token()
            new_refresh_token_hash = hashlib.sha256(new_refresh_token.encode()).hexdigest()

            refresh_token_user.refresh_token_hash = new_refresh_token_hash
            refresh_token_user.save()

            response = Response({"access_token": new_access_token})
            response.set_cookie(
                key="refresh_token",
                value=new_refresh_token,
                httponly=True,
                secure=False,
                samesite="Strict",
                max_age=int(settings.JWT_REFRESH_EXP),
            )

            return response

        except Exception:
            return Response(
                {"message": "Invalid or expired Token"},
                status=status.HTTP_401_UNAUTHORIZED
            )


class CHANGEPASSWORD(APIView):
    authentication_classes = [jwt_authentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = passwordResetSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        user = request.user

        if user.password_hash:
            old_password = data.get("old_password")
            if not old_password:
                return Response(
                    {"message": "Current password required"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if not check_password(old_password, user.password_hash):
                return Response(
                    {"message": "Invalid current password"},
                    status=status.HTTP_401_UNAUTHORIZED
                )

            if check_password(data["new_password"], user.password_hash):
                return Response(
                    {"message": "Your current password cannot be same as previous one"},
                    status=status.HTTP_400_BAD_REQUEST
                )

        user.password_hash = make_password(data["new_password"])
        user.save()
        return Response(
            {"message": "Password updated"},
            status=status.HTTP_200_OK
        )
