from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from app.models.spam import spamRecord
from django.db.models import Count
from django.db.models.functions import TruncDate
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample, OpenApiParameter
from datetime import datetime


class SpamAggregations(APIView):
    permission_classes = (IsAuthenticated,)
    authentication_classes = (JWTAuthentication,)

    @extend_schema(
        tags=['spam-analytics'],
        parameters=[
            OpenApiParameter(
                name='group_by',
                type=str,
                location=OpenApiParameter.QUERY,
                description='Group results by: phone_number or user',
                required=True,
                enum=['phone_number', 'user']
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
            ),
            OpenApiParameter(
                name='min_reports',
                type=int,
                location=OpenApiParameter.QUERY,
                description='Minimum number of reports required',
                required=False,
                examples=[
                    OpenApiExample('Min Reports', value=3)
                ]
            )
        ],
        responses={
            200: OpenApiResponse(
                description="Aggregated spam report statistics",
                examples=[
                    OpenApiExample(
                        'Phone Number Aggregation',
                        value=[{
                            'phone_number': '1234567890',
                            'total_reports': 5,
                            'unique_reporters': 3,
                            'first_reported': '2025-10-01',
                            'last_reported': '2025-10-26'
                        }]
                    ),
                    OpenApiExample(
                        'User Aggregation',
                        value=[{
                            'user_id': 'uuid',
                            'user_name': 'John Doe',
                            'total_reports': 10,
                            'unique_numbers': 8,
                            'first_report': '2025-10-01',
                            'last_report': '2025-10-26'
                        }]
                    )
                ]
            ),
            400: OpenApiResponse(
                description="Invalid parameters",
                examples=[
                    OpenApiExample(
                        'Invalid Group By',
                        value={
                            'error': 'Invalid group_by parameter. Must be phone_number or user.'
                        }
                    )
                ]
            )
        },
        description="Get aggregated statistics about spam reports. Group by phone number or reporting user.",
        summary="Get spam report statistics"
    )
    def get(self, request):
        group_by = request.query_params.get('group_by')
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        min_reports = request.query_params.get('min_reports')

        if group_by not in ['phone_number', 'user']:
            return Response(
                {'error': 'Invalid group_by parameter. Must be phone_number or user.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        queryset = spamRecord.objects.all()

        # Apply date filters if provided
        if date_from:
            try:
                date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
                queryset = queryset.filter(created_at__date__gte=date_from)
            except ValueError:
                return Response(
                    {'error': 'Invalid date_from format. Use YYYY-MM-DD.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        if date_to:
            try:
                date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
                queryset = queryset.filter(created_at__date__lte=date_to)
            except ValueError:
                return Response(
                    {'error': 'Invalid date_to format. Use YYYY-MM-DD.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        if group_by == 'phone_number':
            # Aggregate by phone number
            aggregation = queryset.values('phone_number').annotate(
                total_reports=Count('id'),
                unique_reporters=Count('reported_by', distinct=True),
                first_reported=TruncDate('created_at__min'),
                last_reported=TruncDate('created_at__max')
            ).order_by('-total_reports')
        else:
            # Aggregate by user
            aggregation = queryset.values(
                'reported_by__id',
                'reported_by__first_name',
                'reported_by__last_name'
            ).annotate(
                total_reports=Count('id'),
                unique_numbers=Count('phone_number', distinct=True),
                first_report=TruncDate('created_at__min'),
                last_report=TruncDate('created_at__max')
            ).order_by('-total_reports')

        # Filter by minimum reports if specified
        if min_reports:
            try:
                min_reports = int(min_reports)
                aggregation = aggregation.filter(total_reports__gte=min_reports)
            except ValueError:
                return Response(
                    {'error': 'min_reports must be a number.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        return Response(list(aggregation), status=status.HTTP_200_OK)