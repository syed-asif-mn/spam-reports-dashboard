from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.shortcuts import redirect
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample


class LogoutView(APIView):
    permission_classes = (AllowAny,)

    @extend_schema(
        tags=['Authentication'],
        responses={
            200: OpenApiResponse(
                description="Successfully logged out",
                examples=[
                    OpenApiExample(
                        'Successful Response',
                        value={
                            'message': 'Successfully logged out'
                        }
                    )
                ]
            )
        },
        description="Logout the current user and clear authentication tokens",
        summary="Logout user"
    )
    def get(self, request, *args, **kwargs):
        response = redirect('/api/user/login/')
        response.delete_cookie('access_token', path='/')
        response.delete_cookie('access_token', path='/api/')
        response.delete_cookie('refresh_token', path='/')
        response.delete_cookie('refresh_token', path='/api/')
        response = redirect('/api/dashboard/')
        return response