from rest_framework_simplejwt.authentication import JWTAuthentication
from django.utils.functional import SimpleLazyObject
from django.http import HttpResponseRedirect

class JWTAuthenticationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if (request.path.startswith('/api/schema/') or
            request.path.startswith('/api/swagger/') or
            request.path.startswith('/api/redoc/')):
            return self.get_response(request)

        if (request.path.startswith('/api/user/login/') or 
            request.path.startswith('/api/user/signup')):
            if request.method == 'POST':
                return self.get_response(request)

            token = request.COOKIES.get('access_token')
            if token:
                try:
                    jwt_auth = JWTAuthentication()
                    validated_token = jwt_auth.get_validated_token(token)
                    user = jwt_auth.get_user(validated_token)
                    if user and not request.headers.get('HX-Request'): 
                        return HttpResponseRedirect('/')
                except Exception:
    
                    response = self.get_response(request)
                    response.delete_cookie('access_token')
                    return response
                    
            return self.get_response(request)

        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
        else:
            token = request.COOKIES.get('access_token')
            if not token:
                token = request.GET.get('token')

        if token:
            try:
                jwt_auth = JWTAuthentication()
                validated_token = jwt_auth.get_validated_token(token)
                request.user = jwt_auth.get_user(validated_token)
                if not request.user:
                    raise Exception("Invalid user")
                
    
                if request.GET.get('token'):
                    response = HttpResponseRedirect(request.path.split('?')[0])  # Remove query parameters
                    response.set_cookie(
                        'access_token',
                        token,
                        httponly=True,
                        secure=True,
                        samesite='Strict',
                        max_age=3600
                    )
                    return response

            except Exception:
                if not request.path.startswith('/api/user/login/'):
                    response = HttpResponseRedirect('/api/user/login/')
                    if 'access_token' in request.COOKIES:
                        response.delete_cookie('access_token')
                    return response

        elif not request.path.startswith('/api/') and not request.path.startswith('/admin/'):
            return HttpResponseRedirect('/api/user/login/')

        return self.get_response(request)