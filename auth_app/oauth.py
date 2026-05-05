from django.shortcuts import redirect
from django.conf import settings
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Users, refreshTokens
from .jwt_utils import generate_access_token, generate_refresh_token

import requests
import uuid
import datetime
import hashlib
from urllib.parse import urlencode


class GOOGLE_LOGIN(APIView):
    def get(self, request):
        """
        Redirects to google login page

        """
        google_auth_url = "https://accounts.google.com/o/oauth2/v2/auth"
        state_uid = str(uuid.uuid4())
        request.session["google_oauth_state"] = state_uid

        params = {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "response_type": "code",
            "scope": "openid email profile",
            "access_type": "offline",
            "prompt": "consent",
            "state": state_uid,
        }

        encoded_params = urlencode(params)
        auth_url = f"{google_auth_url}?{encoded_params}"
        return redirect(auth_url)


class GOOGLE_CALLBACK(APIView):
    def get(self, request):

        if request.GET.get("error"):
            return Response({"error": request.GET.get("error")}, status=400)

        code = request.GET.get("code")
        expected_state = request.session.pop("google_oauth_state", None)
        if not expected_state or request.GET.get("state") != expected_state:
            return Response({"error": "Invalid state provided"}, status=400)

        if not code:
            return Response({"error": "No code provided"}, status=400)

        # from code get token
        token_url = "https://oauth2.googleapis.com/token"
        params = {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "code": code,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "grant_type": "authorization_code",
        }

        try:
            token_response = requests.post(token_url, data=params, timeout=10)
            token_json = token_response.json()
        except requests.RequestException:
            return Response({"error": "Failed to exchange code with Google"}, status=502)

        access_token = token_json.get("access_token")
        if not access_token:
            return Response({"error": "Google did not return an access token"}, status=502)

        # from token get user details
        try:
            userinfo_response = requests.get(
                "https://www.googleapis.com/oauth2/v3/userinfo",
                headers={"Authorization": f"Bearer {access_token}"},
                timeout=10,
            )
            userinfo = userinfo_response.json()
        except requests.RequestException:
            return Response({"error": "Failed to fetch user info from Google"}, status=502)

        email = userinfo.get("email")
        if not email:
            return Response({"error": "Google did not return an email"}, status=502)

        # check if user exists if yes map it to existing profile
        user = Users.objects.filter(email=email).first()

        # if not create a new account
        if not user:
            user = Users.objects.create(
                email=email,
                Fname=userinfo.get("name", ""),
                Lname=userinfo.get("family_name", ""),
                UID=uuid.uuid4(),
                role="readonly"
            )

        access_token = generate_access_token(user)
        refresh_token = generate_refresh_token()
        refresh_token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()

        refreshTokens.objects.create(
            UID_Users=user,
            refresh_token_hash=refresh_token_hash,
            expires_at=datetime.datetime.now(tz=datetime.timezone.utc) + datetime.timedelta(
                seconds=int(settings.JWT_REFRESH_EXP))
        )

        # send the new access token and refresh token and redirect to frontpage
        params = urlencode({
            "access_token": access_token,
            "provider": "google",
        })
        response = redirect(f"/?{params}")
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            secure=False,
            samesite="Strict",
            max_age=int(settings.JWT_REFRESH_EXP),
        )

        return response


class GITHUB_LOGIN(APIView):
    def get(self, request):
        github_auth_url = "https://github.com/login/oauth/authorize"
        state_uid = str(uuid.uuid4())
        request.session["github_oauth_state"] = state_uid

        params = {
            "client_id": settings.GITHUB_CLIENT_ID,
            "redirect_uri": settings.GITHUB_REDIRECT_URI,
            "scope": "read:user user:email",
            "state": state_uid
        }

        encoded_params = urlencode(params)
        auth_url = f"{github_auth_url}?{encoded_params}"
        return redirect(auth_url)


class GITHUB_CALLBACK(APIView):
    def get(self, request):

        if request.GET.get("error"):
            return Response({"error": request.GET.get("error")}, status=400)

        code = request.GET.get("code")
        expected_state = request.session.pop("github_oauth_state", None)
        if not expected_state or request.GET.get("state") != expected_state:
            return Response({"error": "Invalid state provided"}, status=400)

        if not code:
            return Response({"error": "No code provided"}, status=400)

        # from code get token
        token_url = "https://github.com/login/oauth/access_token"
        params = {
            "client_id": settings.GITHUB_CLIENT_ID,
            "client_secret": settings.GITHUB_CLIENT_SECRET,
            "code": code,
            "redirect_uri": settings.GITHUB_REDIRECT_URI
        }
        headers = {"Accept": "application/json"}

        try:
            token_response = requests.post(token_url, data=params, timeout=10, headers=headers)
            token_json = token_response.json()
        except requests.RequestException:
            return Response({"error": "Failed to exchange code with GITHUB"}, status=502)

        access_token = token_json.get("access_token")
        if not access_token:
            return Response({"error": "GITHUB did not return an access token"}, status=502)

        # from token get user details
        try:
            userinfo_response = requests.get(
                "https://api.github.com/user",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/vnd.github+json"
                },
                timeout=10,
            )
            userinfo = userinfo_response.json()
        except requests.RequestException:
            return Response({"error": "Failed to fetch user info from Github"}, status=502)

        email = userinfo.get("email")
        if not email:
            email_response = requests.get(
                "https://api.github.com/user/emails",
                headers={"Accept": "application/vnd.github+json", "Authorization": f"Bearer {access_token}"},
                timeout=10,
            ).json()

            primary_email = next((e for e in email_response if e.get("primary") and e.get("verified")), None)

            if not primary_email:
                return Response({"error": "No verified email on github"}, status=400)

            email = primary_email["email"]

        # check if user exists if yes map it to existing profile
        user = Users.objects.filter(email=email).first()
        name_split = (userinfo.get("name") or userinfo.get("login") or "").split(" ", 1)

        # if not create a new account
        if not user:
            user = Users.objects.create(
                email=email,
                Fname=name_split[0],
                Lname=name_split[1] if len(name_split) > 1 else "",
                UID=str(uuid.uuid4()),
                role="readonly"
            )

        access_token = generate_access_token(user)
        refresh_token = generate_refresh_token()
        refresh_token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()

        refreshTokens.objects.create(
            UID_Users=user,
            refresh_token_hash=refresh_token_hash,
            expires_at=datetime.datetime.now(tz=datetime.timezone.utc) + datetime.timedelta(
                seconds=int(settings.JWT_REFRESH_EXP))
        )

        # send the new access token and refresh token and redirect to frontpage
        params = urlencode({
            "access_token": access_token,
            "provider": "github",
        })
        response = redirect(f"/?{params}")
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            secure=False,
            samesite="Strict",
            max_age=int(settings.JWT_REFRESH_EXP),
        )

        return response
