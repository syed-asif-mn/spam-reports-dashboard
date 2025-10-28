from django.urls import path
from app.api.viewsets.spam import CreatespamRecord, GetspamRecord
from app.api.viewsets.spam_aggregations import SpamAggregations

urlpatterns = [
    path('spam', CreatespamRecord.as_view(), name='spam-create'),
    path('spam/list', GetspamRecord.as_view(), name='spam-list'),
    path('spam/stats', SpamAggregations.as_view(), name='spam-stats'),
]
