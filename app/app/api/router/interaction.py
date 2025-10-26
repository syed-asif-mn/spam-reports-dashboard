from django.urls import path
from app.api.viewsets.interaction import CreateInteraction, InteractionStats

urlpatterns = [
    path('interaction', CreateInteraction.as_view(), name='interaction-create'),
    path('interaction/stats', InteractionStats.as_view(), name='interaction-stats'),
]