from rest_framework.response import Response
from app.models.user import User
from app.models.contact import Contact
from django.db.models import Q, Value
from app.serializers import output
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.authentication import JWTAuthentication
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample, OpenApiParameter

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

    @extend_schema(
        tags=['Search'],
        parameters=[
            OpenApiParameter(
                name='q',
                type=str,
                location=OpenApiParameter.QUERY,
                description='Search query - can be a name or phone number',
                required=True,
                examples=[
                    OpenApiExample('Name Search', value='John Doe'),
                    OpenApiExample('Phone Search', value='1234567890')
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
                description="Search results with pagination",
                response=output.SearchOutputSerializer,
                examples=[
                    OpenApiExample(
                        'Successful Response',
                        value={
                            'results': [{
                                'id': 'uuid1',
                                'name': 'John Doe',
                                'phone_number': '1234567890',
                                'type': 'user'
                            }],
                            'total': 1,
                            'page': 1,
                            'page_size': 10,
                            'total_pages': 1
                        }
                    )
                ]
            ),
            400: OpenApiResponse(
                description="Invalid Request",
                examples=[
                    OpenApiExample(
                        'Missing Query',
                        value={
                            'error': 'Search query is required.'
                        }
                    ),
                    OpenApiExample(
                        'Invalid Query',
                        value={
                            'error': 'Invalid search query.'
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
        description="Search for users and contacts by name or phone number. The search automatically determines if you're searching by name or phone number based on the query format.",
        summary="Search users and contacts"
    )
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

    @extend_schema(
        tags=['Search'],
        parameters=[
            OpenApiParameter(
                name='id',
                type=str,
                location=OpenApiParameter.PATH,
                description='UUID of the user or contact to get details for',
                required=True,
                examples=[
                    OpenApiExample('User/Contact UUID', value='550e8400-e29b-41d4-a716-446655440000')
                ]
            )
        ],
        responses={
            200: OpenApiResponse(
                description="Detailed information about the user or contact",
                examples=[
                    OpenApiExample(
                        'User Details',
                        value={
                            'id': 'uuid',
                            'first_name': 'John',
                            'last_name': 'Doe',
                            'phone_number': '1234567890',
                            'email': 'john@example.com',
                            'type': 'user',
                            'reported_spams_count': 5,
                            'last_reported_spam': '2025-10-26T00:00:00Z'
                        }
                    ),
                    OpenApiExample(
                        'Contact Details',
                        value={
                            'id': 'uuid',
                            'name': 'Jane Doe',
                            'phone_number': '0987654321',
                            'created_by': 'uuid',
                            'created_at': '2025-10-26T00:00:00Z',
                            'type': 'contact'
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
            ),
            404: OpenApiResponse(
                description="User or Contact Not Found",
                examples=[
                    OpenApiExample(
                        'Not Found',
                        value={
                            'detail': 'Not found.'
                        }
                    )
                ]
            )
        },
        description="Get detailed information about a user or contact. Email addresses are only shown for your own user profile or contacts.",
        summary="Get user or contact details"
    )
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