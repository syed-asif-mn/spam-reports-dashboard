from django.urls import path
from app.api.viewsets.interaction import (
    CreateInteraction, InteractionStats,
    RecentInteractions, TopContacts,
    SpamReportStats
)

urlpatterns = [
    path('interaction', CreateInteraction.as_view(), name='interaction-create'),
    path('interaction/stats', InteractionStats.as_view(), name='interaction-stats'),
    path('interaction/recent', RecentInteractions.as_view(), name='interaction-recent'),
    path('interaction/top-contacts', TopContacts.as_view(), name='interaction-top-contacts'),
    path('interaction/spam-stats', SpamReportStats.as_view(), name='interaction-spam-stats'),
]