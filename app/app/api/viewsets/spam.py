from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from app.serializers import input, output
from app.models.spam import spamRecord
from django.db import transaction
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample, OpenApiParameter

class CreatespamRecord(APIView):
    permission_classes = (IsAuthenticated,)
    authentication_classes = (JWTAuthentication,)

    input_serializer_class = input.CreatespamRecordInputSerializer
    output_serializer_class = output.SpamRecordOutputSerializer

    @extend_schema(
        tags=['spams'],
        request=input.CreatespamRecordInputSerializer,
        responses={
            201: OpenApiResponse(
                description="spam report created successfully",
                response=output.SpamRecordOutputSerializer,
                examples=[
                    OpenApiExample(
                        'Successful Response',
                        value={
                        "phone_number": "1234567899",
                        "spam_type": "PHISHING",
                        "description": "Attempted phishing via email",
                        "date_occurred": "2025-10-26",
                        "amount_lost": 0
                        }
                    )
                ]
            ),
            400: OpenApiResponse(
                description="Validation Error",
                examples=[
                    OpenApiExample(
                        'Invalid Phone Number',
                        value={
                            'phone_number': ['Invalid phone number specified.']
                        }
                    ),
                    OpenApiExample(
                        'Invalid Data',
                        value={
                            'spam_type': ['Invalid spam type. Choose from PHISHING, VISHING, etc.'],
                            'date_occurred': ['Date cannot be in the future.']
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
        description="Create a new spam report for a phone number. The phone number will be automatically validated.",
        summary="Report new spam",
        examples=[
            OpenApiExample(
                'Request Example',
                value={
                    'phone_number': '1234567890',
                    'spam_type': 'PHISHING',
                    'description': 'Attempted phishing via email',
                    'date_occurred': '2025-10-26',
                    'amount_lost': 0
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
                spam = spamRecord.objects.create(
                    reported_by=user,
                    created_by=user,
                    updated_by=user,
                    **input_serializer.validated_data
                )
                output_serializer = self.output_serializer_class(spam)
            except Exception as e:
                return Response({'error': str(e)},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            return Response(output_serializer.data, status=status.HTTP_201_CREATED)

class GetspamRecord(APIView):
    permission_classes = (IsAuthenticated,)
    authentication_classes = (JWTAuthentication,)

    output_serializer_class = output.SpamRecordOutputSerializer

    @extend_schema(
        tags=['spams'],
        parameters=[
            OpenApiParameter(
                name='contact',
                type=str,
                location=OpenApiParameter.QUERY,
                description='Filter spam records by contact ID',
                required=False,
                examples=[
                    OpenApiExample('Contact UUID', value='550e8400-e29b-41d4-a716-446655440000')
                ]
            ),
            OpenApiParameter(
                name='spam_type',
                type=str,
                location=OpenApiParameter.QUERY,
                description='Filter by spam type (PHISHING, VISHING, etc.)',
                required=False,
                examples=[
                    OpenApiExample('spam Type', value='PHISHING')
                ]
            ),
            OpenApiParameter(
                name='date_from',
                type=str,
                location=OpenApiParameter.QUERY,
                description='Filter records from this date (YYYY-MM-DD)',
                required=False,
                examples=[
                    OpenApiExample('Date From', value='2025-01-01')
                ]
            ),
            OpenApiParameter(
                name='date_to',
                type=str,
                location=OpenApiParameter.QUERY,
                description='Filter records until this date (YYYY-MM-DD)',
                required=False,
                examples=[
                    OpenApiExample('Date To', value='2025-12-31')
                ]
            )
        ],
        responses={
            200: OpenApiResponse(
                description="List of spam records matching the filters",
                response=output.SpamRecordOutputSerializer(many=True),
                examples=[
                    OpenApiExample(
                        'Successful Response',
                        value=[{
                            'id': 'uuid1',
                            'contact': {
                                'id': 'uuid',
                                'name': 'John Doe',
                                'phone_number': '1234567890'
                            },
                            'spam_type': 'PHISHING',
                            'description': 'Attempted phishing via email',
                            'date_occurred': '2025-10-26',
                            'amount_lost': 0,
                            'reported_by': 'uuid',
                            'created_at': '2025-10-26T00:00:00Z'
                        }]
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
        description="Retrieve spam records with optional filtering by contact, spam type, and date range.",
        summary="Get spam reports"
    )
    def get(self, request):
        contact = request.query_params.get('contact')
        spam_type = request.query_params.get('spam_type')
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')

        queryset = spamRecord.objects.all()

        if contact:
            queryset = queryset.filter(contact_id=contact)
        if spam_type:
            queryset = queryset.filter(spam_type=spam_type)
        if date_from:
            queryset = queryset.filter(date_occurred__gte=date_from)
        if date_to:
            queryset = queryset.filter(date_occurred__lte=date_to)

        serializer = self.output_serializer_class(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)