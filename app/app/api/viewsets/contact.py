from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from app.serializers import input, output
from app.models.contact import Contact
from django.db import transaction
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample


class CreateContact(APIView):
    permission_classes = (IsAuthenticated,)
    authentication_classes = (JWTAuthentication,)

    input_serializer_class = input.CreateContactInputSerializer
    output_serializer_class = output.ContactOutputSerializer

    @extend_schema(
        tags=['Contacts'],
        request=input.CreateContactInputSerializer,
        responses={
            201: OpenApiResponse(
                description="Contact created successfully",
                response=output.ContactOutputSerializer,
                examples=[
                    OpenApiExample(
                        'Successful Response',
                        value={
                        "id": "uuid",
                        "first_name": "John",
                        "last_name": "Doe",
                        "full_name": "John Doe",
                        "spammed_by_count": 0,
                        "phone_number": "1234567890"
                        }
                    )
                ]
            ),
            400: OpenApiResponse(
                description="Validation Error",
                examples=[
                    OpenApiExample(
                        'Duplicate Phone Number',
                        value={
                            'phone_number': ['A contact with this phone number already exists.']
                        }
                    ),
                    OpenApiExample(
                        'Invalid Data',
                        value={
                            'first_name': ['This field is required.'],
                            'phone_number': ['Invalid phone number format.']
                        }
                    )
                ]
            ),
            401: OpenApiResponse(
                description="Authentication Failed",
                examples=[
                    OpenApiExample(
                        'Invalid Token',
                        value={
                            'detail': 'Invalid token.'
                        }
                    )
                ]
            )
        },
        description="Create a new contact with basic information. Each user can only create unique contacts based on phone number.",
        summary="Create new contact",
        examples=[
            OpenApiExample(
                'Request Example',
                value={
                    'first_name': 'John',
                    'last_name': 'Doe',
                    'phone_number': '1234567890',
                    'email': 'john@example.com',
                    'address': '123 Main St'
                }
            )
        ]
    )
    def post(self, request):
        input_serializer = self.input_serializer_class(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        user = request.user
        with transaction.atomic():
            try: 
                contact = Contact.objects.create(
                    created_by=user,
                    updated_by=user,
                    **input_serializer.validated_data
                )
                output_serializer = self.output_serializer_class(contact)
            except Exception as e:
                return Response({'error': str(e)},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            return Response(output_serializer.data, status=status.HTTP_201_CREATED)