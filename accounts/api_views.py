from django.contrib.auth import authenticate
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.authtoken.models import Token

from .models import Profile
from .serializers import ProfileSerializer


@api_view(["POST"])
@permission_classes([AllowAny])
def api_register(request):
    """Create an account using the same validation as the website register form."""
    form = UserCreationForm(data=request.data)

    if not form.is_valid():
        return Response(
            {"status": "error", "errors": form.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    user = form.save()
    Profile.objects.get_or_create(user=user)

    return Response(
        {
            "status": "success",
            "message": "Account created successfully.",
            "username": user.username,
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def api_login(request):
    username = request.data.get("username", "")
    password = request.data.get("password", "")

    user = authenticate(request, username=username, password=password)

    if user is None:
        return Response(
            {"status": "error", "message": "Invalid username or password."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    token, _ = Token.objects.get_or_create(user=user)

    return Response(
        {
            "status": "success",
            "message": "Login successful.",
            "username": user.username,
            "token": token.key,
            "is_staff": user.is_staff,
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def api_logout(request):
    Token.objects.filter(user=request.user).delete()

    return Response(
        {"status": "success", "message": "Logout successful."},
        status=status.HTTP_200_OK,
    )


@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def api_me(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)

    if request.method == "GET":
        serializer = ProfileSerializer(profile)
        return Response(serializer.data, status=status.HTTP_200_OK)

    serializer = ProfileSerializer(
        profile,
        data=request.data,
        partial=True,
    )

    if serializer.is_valid():
        serializer.save()
        return Response(
            {
                "status": "success",
                "message": "Profile updated successfully.",
                "profile": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    return Response(
        {"status": "error", "errors": serializer.errors},
        status=status.HTTP_400_BAD_REQUEST,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def api_change_password(request):
    old_password = request.data.get("old_password", "")
    new_password = request.data.get("new_password", "")

    if not request.user.check_password(old_password):
        return Response(
            {"old_password": "Current password is incorrect."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        validate_password(new_password, user=request.user)
    except DjangoValidationError as error:
        return Response(
            {"new_password": error.messages},
            status=status.HTTP_400_BAD_REQUEST,
        )

    request.user.set_password(new_password)
    request.user.save()
    Token.objects.filter(user=request.user).delete()

    return Response(
        {
            "status": "success",
            "message": "Password changed successfully. Please log in again.",
        },
        status=status.HTTP_200_OK,
    )
