from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from app.serializers import input, output
from app.models.interaction import Interaction, InteractionType
from app.models.user import User
from django.db import transaction
from django.db.models import (
    Count, Avg, F, Q, 
    DateTimeField, ExpressionWrapper,
    IntegerField, FloatField
)
from django.db.models.functions import ExtractHour
from django.utils import timezone
from datetime import timedelta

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