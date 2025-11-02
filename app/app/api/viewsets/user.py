from rest_framework.response import Response
from app.serializers import input, output
from app.models.user import User
from rest_framework.views import APIView
from rest_framework import status, serializers
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.authentication import JWTAuthentication
from django.db import transaction
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample, extend_schema_view
from django.views.generic import TemplateView
from django.shortcuts import render, redirect


class LogoutUser(APIView, TemplateView):
    template_name = 'auth/logout.html'

    def get(self, request, *args, **kwargs):
        response = render(request, self.template_name)
        response.delete_cookie('access_token')
        response.delete_cookie('auth_token')
        response.delete_cookie('refresh_token')
        return response


class AuthResponseSerializer(serializers.Serializer):
    user = output.UserOutputSerializer()
    tokens = serializers.SerializerMethodField()
    redirect_url = serializers.CharField()

    def get_tokens(self, obj):
        return {
            'access': obj.get('tokens', {}).get('access'),
            'refresh': obj.get('tokens', {}).get('refresh')
        }


@extend_schema_view(
    get=extend_schema(exclude=True)
)
class CreateUser(APIView, TemplateView):
    template_name = 'auth/signup.html'
    permission_classes = (AllowAny,)
    input_serializer_class = input.CreateUserInputSerializer
    output_serializer_class = output.UserOutputSerializer

    def get(self, request, *args, **kwargs):
        return render(request, self.template_name)

    @extend_schema(
        tags=['Authentication'],
        request=input.CreateUserInputSerializer,
        responses={
            201: OpenApiResponse(
                description="User created successfully",
                response=AuthResponseSerializer
            ),
            400: OpenApiResponse(
                description="Validation Error",
                response=serializers.Serializer,
                examples=[
                    OpenApiExample(
                        'Validation Error',
                        value={
                            'phone_number': ['A user with this phone number already exists.'],
                            'password': ['This field is required.'],
                            'first_name': ['This field is required.']
                        }
                    )
                ]
            )
        },
        description="Create a new user account with phone number authentication",
        summary="Sign up new user",
        examples=[
            OpenApiExample(
                'Request Example',
                value={
                    'first_name': 'John',
                    'last_name': 'Doe',
                    'phone_number': '1234567890',
                    'email': 'john@example.com',
                    'password': 'securepass123'
                }
            )
        ]
    )
    def post(self, request, *args, **kwargs):
        input_serializer = self.input_serializer_class(data=request.data)
        input_serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            validated_data = input_serializer.validated_data

            user = User.objects.create_user(
                first_name=validated_data['first_name'],
                last_name=validated_data.get('last_name', ''),
                email=validated_data.get('email', ''),
                phone_number=validated_data['phone_number'],
                password=validated_data['password']
            )

            refresh = RefreshToken.for_user(user)
            access_token = str(refresh.access_token)
            refresh_token = str(refresh)
            
            output_serializer = self.output_serializer_class(user)
            response_data = {
                'user': output_serializer.data,
                'tokens': {
                    'access': access_token,
                    'refresh': refresh_token
                },
                'redirect_url': '/'
            }
            
            response = Response(response_data, status=status.HTTP_201_CREATED)
            
            response.set_cookie(
                'auth_token',
                access_token,
                httponly=True,
                secure=True,
                samesite='Strict',
                max_age=3600  # 1 hour
            )

            response.set_cookie(
                'access_token',
                access_token,
                httponly=False,
                secure=True,
                samesite='Strict',
                max_age=3600
            )
            return response


@method_decorator(csrf_exempt, name='dispatch')
@extend_schema_view(
    get=extend_schema(exclude=True)
)
class LoginUser(APIView, TemplateView):
    template_name = 'auth/login.html'
    permission_classes = (AllowAny,)
    input_serializer_class = input.LoginUserInputSerializer
    output_serializer_class = output.UserOutputSerializer

    def get(self, request, *args, **kwargs):
        return render(request, self.template_name)

    @extend_schema(
        tags=['Authentication'],
        request=input.LoginUserInputSerializer,
        responses={
            200: OpenApiResponse(
                description="Login successful",
                response=AuthResponseSerializer
            ),
            400: OpenApiResponse(
                description="Invalid credentials",
                response=serializers.Serializer,
                examples=[
                    OpenApiExample(
                        'Invalid Password',
                        value={
                            'error': 'Invalid password.'
                        }
                    ),
                    OpenApiExample(
                        'User Not Found',
                        value={
                            'phone_number': ['A user with this phone number does not exist.']
                        }
                    )
                ]
            )
        },
        description="Login with phone number and password to get authentication tokens",
        summary="User login",
        examples=[
            OpenApiExample(
                'Request Example',
                value={
                    'phone_number': '1234567890',
                    'password': 'securepass123'
                }
            )
        ]
    )
    def post(self, request, *args, **kwargs):
        input_serializer = self.input_serializer_class(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                try:
                    user = User.objects.get(phone_number=input_serializer.validated_data['phone_number'])
                except User.DoesNotExist:
                    return Response(
                        {
                            'error': 'User not found.'
                        },
                        status=status.HTTP_404_NOT_FOUND
                    )

                if not user.check_password(input_serializer.validated_data['password']):
                    return Response(
                        {
                            'error': 'Invalid password.'
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )

                refresh = RefreshToken.for_user(user)
                access_token = str(refresh.access_token)
                refresh_token = str(refresh)
                
                user.last_login = timezone.now()
                user.save()
                
                output_serializer = self.output_serializer_class(user)
                response_data = {
                    'user': output_serializer.data,
                    'tokens': {
                        'access': access_token,
                        'refresh': refresh_token
                    },
                    'redirect_url': '/'
                }
                
                response = Response(response_data, status=status.HTTP_200_OK)

                response.set_cookie(
                    'auth_token',
                    access_token,
                    httponly=True,
                    secure=True,
                    samesite='Strict',
                    max_age=3600
                )
                
                response.set_cookie(
                    'access_token',
                    access_token,
                    httponly=False,
                    secure=True,
                    samesite='Strict',
                    max_age=3600
                )
                return response
        except Exception as e:
            return Response(
                {
                    'error': str(e)
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )