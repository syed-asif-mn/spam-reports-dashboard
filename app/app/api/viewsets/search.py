from rest_framework.response import Response
from app.models.user import User
from app.models.contact import Contact
from django.db.models import Q, Value
from app.serializers import output
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.authentication import JWTAuthentication

def get_query_type(query):
    query_type_map = {
        'phone_number': lambda q: any(c.isdigit() for c in q),
        'name': lambda q: not any(c.isdigit() for c in q)
    }
    try:
        for query_type, condition in query_type_map.items():
            if condition(query):
                return query_type
    except Exception:
        return None


class SearchView(APIView):
    permission_classes = (IsAuthenticated,)
    authentication_classes = (JWTAuthentication,)
    output_serializer_class = output.SearchOutputSerializer

    def get(self, request):
        query = request.query_params.get('q', None)
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 10))
        
        if not query:
            return Response({'error': 'Search query is required.'}, status=400)

        search_type = get_query_type(query)
        from app.utils.search_utils import search_by_phone, search_by_name

        if search_type == 'phone_number':
            results, total = search_by_phone(query, User, Contact)
        elif search_type == 'name':
            results, total = search_by_name(query, User, Contact)
        else:
            return Response({'error': 'Invalid search query.'}, status=400)

        # Pagination
        start = (page - 1) * page_size
        end = start + page_size
        paginated_results = results[start:end]

        # Remove duplicates based on phone number
        seen = set()
        unique_results = []
        for result in paginated_results:
            if result.phone_number not in seen:
                seen.add(result.phone_number)
                unique_results.append(result)

        output_serializer = self.output_serializer_class(unique_results, many=True)
        
        return Response({
            'results': output_serializer.data,
            'total': total,
            'page': page,
            'page_size': page_size,
            'total_pages': (total + page_size - 1) // page_size
        })

        

class SearchDetailsView(APIView):
    permission_classes = (IsAuthenticated,)
    authentication_classes = (JWTAuthentication,)
    output_user_serializer_class = output.SearchDetailsUserOutputSerializer
    output_contact_serializer_class = output.ContactOutputSerializer

    def get(self, request, id):
        user = User.objects.get(id=id)
        if user:
            is_contact_of_user = user.created_contacts.filter(created_by=request.user).exists()
            if is_contact_of_user:
                user.email = None

            output_serializer = self.output_user_serializer_class(user)
            return Response(output_serializer.data)
        else:
            contact = Contact.objects.get(id=id)        
            output_serializer = self.output_contact_serializer_class(contact)
            return Response(output_serializer.data)