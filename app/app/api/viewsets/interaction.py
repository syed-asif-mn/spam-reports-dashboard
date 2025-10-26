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
from app.models.scam import ScamRecord

class CreateInteraction(APIView):
    permission_classes = (IsAuthenticated,)
    authentication_classes = (JWTAuthentication,)
    input_serializer_class = input.CreateInteractionInputSerializer
    output_serializer_class = output.InteractionOutputSerializer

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
        spam_stats = ScamRecord.objects.filter(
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
        
        # Aggregate overall statistics
        stats = {
            'total_calls': base_qs.filter(type=InteractionType.CALL).count(),
            'total_messages': base_qs.filter(type=InteractionType.MESSAGE).count(),
            'total_spam_reports': base_qs.filter(type=InteractionType.SPAM_REPORT).count(),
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
        
        output_serializer = self.output_serializer_class(stats)
        return Response(output_serializer.data)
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
        
        # Aggregate overall statistics
        stats = {
            'total_calls': base_qs.filter(type=InteractionType.CALL).count(),
            'total_messages': base_qs.filter(type=InteractionType.MESSAGE).count(),
            'total_spam_reports': base_qs.filter(type=InteractionType.SPAM_REPORT).count(),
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
            item['hour']: item['count'] 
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