from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from app.serializers import input, output
from app.models.interaction import Interaction, InteractionType
from django.db import transaction
from django.db.models import (
    Count, Avg, Q, Max, Min
)
from django.contrib.postgres.aggregates import ArrayAgg
from django.db.models.functions import ExtractHour
from django.utils import timezone
from datetime import timedelta
from django.core.paginator import Paginator
from app.models.user import User
from app.models.spam import spamRecord
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample, OpenApiParameter

class CreateInteraction(APIView):
    permission_classes = (IsAuthenticated,)
    authentication_classes = (JWTAuthentication,)
    input_serializer_class = input.CreateInteractionInputSerializer
    output_serializer_class = output.InteractionOutputSerializer

    @extend_schema(
        tags=['Interactions'],
        request=input.CreateInteractionInputSerializer,
        responses={
            201: OpenApiResponse(
                description="Interaction recorded successfully",
                response=output.InteractionOutputSerializer,
                examples=[
                    OpenApiExample(
                        'Call Interaction',
                        value={
                            'id': 'uuid',
                            'initiator': {
                                'id': 'uuid',
                                'name': 'John Doe',
                                'phone_number': '1234567890'
                            },
                            'receiver_phone': '0987654321',
                            'receiver_user': {
                                'id': 'uuid',
                                'name': 'Jane Smith',
                                'phone_number': '0987654321'
                            },
                            'type': 'CALL',
                            'duration': 120,
                            'created_at': '2025-10-26T14:30:00Z'
                        }
                    ),
                    OpenApiExample(
                        'Message Interaction',
                        value={
                            'id': 'uuid',
                            'initiator': {
                                'id': 'uuid',
                                'name': 'John Doe',
                                'phone_number': '1234567890'
                            },
                            'receiver_phone': '0987654321',
                            'receiver_user': None,
                            'type': 'MESSAGE',
                            'message_content': 'Hello!',
                            'created_at': '2025-10-26T14:30:00Z'
                        }
                    )
                ]
            ),
            400: OpenApiResponse(
                description="Validation Error",
                examples=[
                    OpenApiExample(
                        'Invalid Data',
                        value={
                            'receiver_phone': ['Invalid phone number format.'],
                            'type': ['Invalid interaction type.']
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
        description="Record a new interaction (call, message, or spam report) with another user or phone number.",
        summary="Record new interaction",
        examples=[
            OpenApiExample(
                'Call Example',
                value={
                    'receiver_phone': '0987654321',
                    'type': 'CALL',
                    'duration': 120
                }
            ),
            OpenApiExample(
                'Message Example',
                value={
                    'receiver_phone': '0987654321',
                    'type': 'MESSAGE',
                    'message_content': 'Hello!'
                }
            )
        ]
    )
    def post(self, request):
        input_serializer = self.input_serializer_class(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        
        user = request.user
        data = input_serializer.validated_data
        
        with transaction.atomic():
            # Try to find receiver user by phone number
            receiver_user = User.objects.filter(
                phone_number=data['receiver_phone']
            ).first()
            
            try:
                interaction = Interaction.objects.create(
                    initiator=user,
                    receiver_phone=data['receiver_phone'],
                    receiver_user=receiver_user,
                    type=data['type'],
                    duration=data.get('duration'),
                    message_content=data.get('message_content'),
                    metadata=data.get('metadata', {}),
                    created_by=user,
                    updated_by=user
                )
                output_serializer = self.output_serializer_class(interaction)
            except Exception as e:
                return Response(
                    {'error': str(e)},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            return Response(
                output_serializer.data,
                status=status.HTTP_201_CREATED
            )

class RecentInteractions(APIView):
    permission_classes = (IsAuthenticated,)
    authentication_classes = (JWTAuthentication,)
    output_serializer_class = output.InteractionOutputSerializer

    @extend_schema(
        tags=['Interactions'],
        parameters=[
            OpenApiParameter(
                name='type',
                type=str,
                location=OpenApiParameter.QUERY,
                description='Filter by interaction type (CALL, MESSAGE, SPAM_REPORT)',
                required=False,
                examples=[
                    OpenApiExample('Filter by Calls', value='CALL'),
                    OpenApiExample('Filter by Messages', value='MESSAGE')
                ]
            ),
            OpenApiParameter(
                name='page',
                type=int,
                location=OpenApiParameter.QUERY,
                description='Page number for pagination',
                required=False,
                examples=[
                    OpenApiExample('Page Number', value=1)
                ]
            ),
            OpenApiParameter(
                name='page_size',
                type=int,
                location=OpenApiParameter.QUERY,
                description='Number of results per page',
                required=False,
                examples=[
                    OpenApiExample('Page Size', value=10)
                ]
            )
        ],
        responses={
            200: OpenApiResponse(
                description="Recent interactions with pagination",
                response=output.InteractionOutputSerializer,
                examples=[
                    OpenApiExample(
                        'Successful Response',
                        value={
                            'results': [{
                                'id': 'uuid',
                                'initiator': {
                                    'id': 'uuid',
                                    'name': 'John Doe',
                                    'phone_number': '1234567890'
                                },
                                'receiver_phone': '0987654321',
                                'receiver_user': {
                                    'id': 'uuid',
                                    'name': 'Jane Smith',
                                    'phone_number': '0987654321'
                                },
                                'type': 'CALL',
                                'duration': 120,
                                'created_at': '2025-10-26T14:30:00Z'
                            }],
                            'total': 50,
                            'pages': 5,
                            'current_page': 1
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
        description="Get recent interactions for the authenticated user. Includes both initiated and received interactions.",
        summary="List recent interactions"
    )
    def get(self, request):
        user = request.user
        interaction_type = request.query_params.get('type')
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 10))

        # Base query
        interactions = Interaction.objects.filter(
            Q(initiator=user) | Q(receiver_user=user)
        ).select_related(
            'initiator', 'receiver_user'
        ).order_by('-created_at')

        # Apply type filter if specified
        if interaction_type and interaction_type in InteractionType.values:
            interactions = interactions.filter(type=interaction_type)

        # Paginate results
        paginator = Paginator(interactions, page_size)
        page_obj = paginator.get_page(page)

        return Response({
            'results': self.output_serializer_class(page_obj, many=True).data,
            'total': paginator.count,
            'pages': paginator.num_pages,
            'current_page': page
        })

        # Base query
        interactions = Interaction.objects.filter(
            Q(initiator=user) | Q(receiver_user=user)
        ).select_related(
            'initiator', 'receiver_user'
        ).order_by('-created_at')

        # Apply type filter if specified
        if interaction_type and interaction_type in InteractionType.values:
            interactions = interactions.filter(type=interaction_type)

        # Paginate results
        paginator = Paginator(interactions, page_size)
        page_obj = paginator.get_page(page)

        return Response({
            'results': self.output_serializer_class(page_obj, many=True).data,
            'total': paginator.count,
            'pages': paginator.num_pages,
            'current_page': page
        })

class TopContacts(APIView):
    permission_classes = (IsAuthenticated,)
    authentication_classes = (JWTAuthentication,)
    output_serializer_class = output.TopContactSerializer

    @extend_schema(
        tags=['Interactions'],
        parameters=[
            OpenApiParameter(
                name='limit',
                type=int,
                location=OpenApiParameter.QUERY,
                description='Maximum number of top contacts to return',
                required=False,
                examples=[
                    OpenApiExample('Limit', value=10)
                ]
            ),
            OpenApiParameter(
                name='days',
                type=int,
                location=OpenApiParameter.QUERY,
                description='Number of days to look back',
                required=False,
                examples=[
                    OpenApiExample('Time Period', value=30)
                ]
            )
        ],
        responses={
            200: OpenApiResponse(
                description="List of top contacts based on interaction frequency",
                response=output.TopContactSerializer,
                examples=[
                    OpenApiExample(
                        'Successful Response',
                        value=[{
                            'phone_number': '0987654321',
                            'contact_name': 'Jane Smith',
                            'is_registered': True,
                            'total_interactions': 50,
                            'last_interaction': '2025-10-26T14:30:00Z',
                            'interaction_types': {
                                'calls': 30,
                                'messages': 15,
                                'spam_reports': 5
                            }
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
        description="Get a list of most frequently contacted numbers with detailed interaction statistics.",
        summary="Get top contacts"
    )
    def get(self, request):
        user = request.user
        limit = int(request.query_params.get('limit', 10))
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now() - timedelta(days=days)

        # Get all interactions for the user
        interactions = Interaction.objects.filter(
            Q(initiator=user) | Q(receiver_user=user),
            created_at__gte=start_date
        )

        # Aggregate contact statistics
        top_contacts = interactions.values(
            'receiver_phone'
        ).annotate(
            total_interactions=Count('id'),
            last_interaction=Max('created_at'),
            calls=Count('id', filter=Q(type=InteractionType.CALL)),
            messages=Count('id', filter=Q(type=InteractionType.MESSAGE)),
            spam_reports=Count('id', filter=Q(type=InteractionType.SPAM_REPORT))
        ).order_by('-total_interactions')[:limit]

        # Enhance with contact details
        results = []
        for contact in top_contacts:
            # Try to find user by phone number
            user_contact = User.objects.filter(phone_number=contact['receiver_phone']).first()
            
            result = {
                'phone_number': contact['receiver_phone'],
                'contact_name': user_contact.get_full_name() if user_contact else 'Unknown',
                'is_registered': bool(user_contact),
                'total_interactions': contact['total_interactions'],
                'last_interaction': contact['last_interaction'],
                'interaction_types': {
                    'calls': contact['calls'],
                    'messages': contact['messages'],
                    'spam_reports': contact['spam_reports']
                }
            }
            results.append(result)

        return Response(self.output_serializer_class(results, many=True).data)

class SpamReportStats(APIView):
    permission_classes = (IsAuthenticated,)
    authentication_classes = (JWTAuthentication,)
    output_serializer_class = output.SpamReportStatsSerializer

    @extend_schema(
        tags=['Interactions'],
        parameters=[
            OpenApiParameter(
                name='phone_number',
                type=str,
                location=OpenApiParameter.QUERY,
                description='Filter statistics for a specific phone number',
                required=False,
                examples=[
                    OpenApiExample('Phone Number', value='1234567890')
                ]
            ),
            OpenApiParameter(
                name='min_reports',
                type=int,
                location=OpenApiParameter.QUERY,
                description='Minimum number of spam reports required',
                required=False,
                examples=[
                    OpenApiExample('Min Reports', value=1)
                ]
            ),
            OpenApiParameter(
                name='days',
                type=int,
                location=OpenApiParameter.QUERY,
                description='Number of days to look back',
                required=False,
                examples=[
                    OpenApiExample('Time Period', value=30)
                ]
            )
        ],
        responses={
            200: OpenApiResponse(
                description="Spam report statistics for phone numbers",
                response=output.SpamReportStatsSerializer,
                examples=[
                    OpenApiExample(
                        'Successful Response',
                        value=[{
                            'phone_number': '1234567890',
                            'total_reports': 5,
                            'first_reported_at': '2025-09-26T10:00:00Z',
                            'last_reported_at': '2025-10-26T14:30:00Z',
                            'unique_reporters': 3,
                            'is_registered_user': True,
                            'reported_by_names': ['John', 'Jane', 'Alice']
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
        description="Get detailed statistics about spam reports, including frequency and reporters.",
        summary="Get spam report statistics"
    )
    def get(self, request):
        # Get query parameters
        phone_number = request.query_params.get('phone_number')
        min_reports = int(request.query_params.get('min_reports', 1))
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now() - timedelta(days=days)

        # Base query for spam reports
        query = Q(created_at__gte=start_date)
        if phone_number:
            query &= Q(phone_number=phone_number)

        # Get spam statistics
        spam_stats = spamRecord.objects.filter(
            query
        ).values(
            'phone_number'
        ).annotate(
            total_reports=Count('id'),
            first_reported_at=Min('created_at'),
            last_reported_at=Max('created_at'),
            unique_reporters=Count('reported_by', distinct=True),
            reporter_names=ArrayAgg('reported_by__first_name', distinct=True)
        ).filter(
            total_reports__gte=min_reports
        ).order_by('-total_reports')

        # Enhance with user information
        results = []
        for stat in spam_stats:
            # Check if number belongs to registered user
            user = User.objects.filter(phone_number=stat['phone_number']).first()
            
            result = {
                **stat,
                'is_registered_user': bool(user),
                'reported_by_names': [name for name in stat['reporter_names'] if name]
            }
            results.append(result)

        return Response(self.output_serializer_class(results, many=True).data)

class InteractionStats(APIView):
    permission_classes = (IsAuthenticated,)
    authentication_classes = (JWTAuthentication,)
    output_serializer_class = output.InteractionStatsSerializer

    @extend_schema(
        tags=['Interactions'],
        parameters=[
            OpenApiParameter(
                name='days',
                type=int,
                location=OpenApiParameter.QUERY,
                description='Number of days to analyze',
                required=False,
                examples=[
                    OpenApiExample('Time Period', value=30)
                ]
            )
        ],
        responses={
            200: OpenApiResponse(
                description="Detailed interaction statistics for the user",
                response=output.InteractionStatsSerializer,
                examples=[
                    OpenApiExample(
                        'Successful Response',
                        value={
                            'total_calls': 100,
                            'total_messages': 50,
                            'total_spam_reports': 5,
                            'average_call_duration': 180,
                            'total_unique_contacts': 25,
                            'interactions_by_type': {
                                'CALL': 100,
                                'MESSAGE': 50,
                                'SPAM_REPORT': 5
                            },
                            'interactions_by_hour': {
                                '09': 15,
                                '10': 20,
                                '11': 25,
                                '12': 30,
                                '13': 20,
                                '14': 15,
                                '15': 10
                            }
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
        description="Get comprehensive interaction statistics including totals, averages, and hourly distribution.",
        summary="Get interaction statistics"
    )
    def get(self, request):
        user = request.user
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now() - timedelta(days=days)
        
        # Base queryset for user's interactions
        base_qs = Interaction.objects.filter(
            Q(initiator=user) | Q(receiver_user=user),
            created_at__gte=start_date
        )
        
        # Calculate basic stats
        type_counts = base_qs.values('type').annotate(
            count=Count('id')
        )
        
        # Get spam reports count from spamRecord model
        spam_reports_count = spamRecord.objects.filter(
            reported_by=user,
            created_at__gte=start_date
        ).count()
        
        # Aggregate overall statistics
        stats = {
            'total_calls': base_qs.filter(type=InteractionType.CALL).count(),
            'total_messages': base_qs.filter(type=InteractionType.MESSAGE).count(),
            'total_spam_reports': spam_reports_count,
            'average_call_duration': base_qs.filter(
                type=InteractionType.CALL
            ).aggregate(
                avg_duration=Avg('duration')
            )['avg_duration'] or 0,
            'total_unique_contacts': base_qs.values('receiver_phone').distinct().count(),
            'interactions_by_type': {
                item['type']: item['count'] 
                for item in type_counts
            },
        }
        
        # Get hourly distribution
        hourly_stats = base_qs.annotate(
            hour=ExtractHour('created_at')
        ).values('hour').annotate(
            count=Count('id')
        ).order_by('hour')
        
        stats['interactions_by_hour'] = {
            str(item['hour']).zfill(2): item['count'] 
            for item in hourly_stats
        }
        
        # Get top contacts
        top_contacts = base_qs.values(
            'receiver_phone'
        ).annotate(
            interaction_count=Count('id')
        ).order_by(
            '-interaction_count'
        )[:10]
        
        stats['top_contacts'] = list(top_contacts)
        
        output_serializer = self.output_serializer_class(stats)
        return Response(output_serializer.data)