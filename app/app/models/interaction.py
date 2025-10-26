from django.db import models
from app.models import TimeStampModelMixin
import uuid
from django.contrib.postgres.fields import JSONField
from django.db.models import Index, Q

class InteractionType(models.TextChoices):
    CALL = 'CALL', 'Call'
    MESSAGE = 'MESSAGE', 'Message'
    SPAM_REPORT = 'SPAM_REPORT', 'Spam Report'

class Interaction(TimeStampModelMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Core fields
    initiator = models.ForeignKey(
        'User',
        on_delete=models.SET_NULL,
        related_name='initiated_interactions',
        null=True
    )
    receiver_phone = models.CharField(max_length=10)  # Store phone number directly for non-user receivers
    receiver_user = models.ForeignKey(
        'User',
        on_delete=models.SET_NULL,
        related_name='received_interactions',
        null=True,
        blank=True
    )
    type = models.CharField(
        max_length=20,
        choices=InteractionType.choices
    )
    
    # Metadata fields
    metadata = JSONField(default=dict)  # Flexible storage for type-specific data
    duration = models.PositiveIntegerField(null=True, blank=True)  # For calls
    message_content = models.TextField(null=True, blank=True)  # For messages
    
    # Tracking fields
    created_by = models.ForeignKey(
        'User',
        on_delete=models.SET_NULL,
        related_name='created_interactions',
        null=True
    )
    updated_by = models.ForeignKey(
        'User',
        on_delete=models.SET_NULL,
        related_name='updated_interactions',
        null=True
    )

    class Meta:
        indexes = [
            # Optimize common queries
            Index(fields=['type', '-created_at']),  # For type-based filtering and sorting
            Index(fields=['initiator', '-created_at']),  # For user activity queries
            Index(fields=['receiver_user', '-created_at']),  # For received interactions
            Index(fields=['receiver_phone', '-created_at']),  # For phone number based queries
            
            # Compound indexes for common query patterns
            Index(fields=['type', 'initiator', '-created_at']),
            Index(fields=['type', 'receiver_phone', '-created_at']),
        ]
        
        # Add constraints
        constraints = [
            # Ensure we have either receiver_user or receiver_phone
            models.CheckConstraint(
                check=Q(receiver_user__isnull=False) | Q(receiver_phone__isnull=False),
                name='interaction_has_receiver'
            )
        ]

    @property
    def receiver(self):
        """Get the receiver, preferring User object if available"""
        return self.receiver_user or self.receiver_phone

    def save(self, *args, **kwargs):
        # If we have a receiver_user, ensure receiver_phone is synced
        if self.receiver_user and not self.receiver_phone:
            self.receiver_phone = self.receiver_user.phone_number
        super().save(*args, **kwargs)