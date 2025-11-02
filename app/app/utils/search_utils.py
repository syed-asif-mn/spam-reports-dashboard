from django.db.models import F, Q, Value, FloatField
from django.db.models.functions import Greatest
from django.contrib.postgres.search import (
    SearchVector, SearchQuery, 
    SearchRank, TrigramSimilarity
)

def calculate_name_similarity(query_first, query_last, obj):
    """
    Calculate similarity score between query and name fields
    using trigram similarity
    """
    first_name_sim = TrigramSimilarity('first_name', query_first)
    last_name_sim = TrigramSimilarity('last_name', query_last)
    
    return Greatest(first_name_sim, last_name_sim)

def search_by_phone(phone_number, user_model, contact_model):
    """Search exactly by phone number across users and contacts"""
    from app.utils.phone_utils import standardize_phone_number
    
    try:
        standardized = standardize_phone_number(phone_number)
    except ValueError:
        return [], 0
        
    users = user_model.objects.filter(phone_number=standardized)
    contacts = contact_model.objects.filter(phone_number=standardized)
    
    results = list(users) + list(contacts)
    return results, len(results)

def search_by_name(name, user_model, contact_model):
    """
    Search by name using trigram similarity for fuzzy matching
    Returns results sorted by similarity score
    """
    # Split name into parts
    name_parts = name.split()
    first_name = name_parts[0]
    last_name = name_parts[-1] if len(name_parts) > 1 else ""
    
    # Search users
    users = user_model.objects.annotate(
        similarity=calculate_name_similarity(first_name, last_name, F('first_name'))
    ).filter(similarity__gt=0.3)
    
    # Search contacts
    contacts = contact_model.objects.annotate(
        similarity=calculate_name_similarity(first_name, last_name, F('first_name'))
    ).filter(similarity__gt=0.3)
    
    # Combine and sort results
    results = list(users) + list(contacts)
    results.sort(key=lambda x: x.similarity, reverse=True)
    
    return results, len(results)