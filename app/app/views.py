from django.views.generic import TemplateView
from django.contrib.auth.mixins import UserPassesTestMixin
from rest_framework_simplejwt.authentication import JWTAuthentication
from django.http import HttpResponseRedirect, JsonResponse


from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

@method_decorator(csrf_exempt, name='dispatch')
class LoginView(TemplateView):
    template_name = 'auth/login.html'

    def get(self, request, *args, **kwargs):
        if request.GET.get('action') == 'logout':
            response = super().get(request, *args, **kwargs)
            response.delete_cookie('access_token', path='/')
            response.delete_cookie('access_token', path='/api/')
            response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
            response['Pragma'] = 'no-cache'
            response['Expires'] = '0'
            return response

        token = request.COOKIES.get('access_token')
        if token and not request.GET.get('action') == 'logout':
            try:
                jwt_auth = JWTAuthentication()
                validated_token = jwt_auth.get_validated_token(token)
                user = jwt_auth.get_user(validated_token)
                if user:
                    return HttpResponseRedirect('/')
            except Exception:
                response = super().get(request, *args, **kwargs)
                response.delete_cookie('access_token', path='/')
                response.delete_cookie('access_token', path='/api/')
                return response
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        if request.headers.get('Accept', '').startswith('application/json'):
            from app.api.viewsets.user import LoginUser
            api_view = LoginUser.as_view()
            response = api_view(request, *args, **kwargs)
            if response.status_code == 200:
                return response
            return JsonResponse(
                {'error': response.data.get('error', 'Login failed')},
                status=response.status_code
            )
        return super().get(request, *args, **kwargs)



@method_decorator(csrf_exempt, name='dispatch')
class SignupView(TemplateView):
    template_name = 'auth/signup.html'

    def get(self, request, *args, **kwargs):
        token = request.COOKIES.get('access_token')
        if token:
            try:
                jwt_auth = JWTAuthentication()
                validated_token = jwt_auth.get_validated_token(token)
                jwt_auth.get_user(validated_token)
                return HttpResponseRedirect('/')
            except Exception:
                pass
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        if request.headers.get('Accept', '').startswith('application/json'):
            from app.api.viewsets.user import CreateUser
            api_view = CreateUser.as_view()
            response = api_view(request, *args, **kwargs)
            if response.status_code == 201:
                return response
            return JsonResponse(
                {'error': response.data.get('error', 'Signup failed')},
                status=response.status_code
            )
        return super().get(request, *args, **kwargs)


class DashboardView(UserPassesTestMixin, TemplateView):
    template_name = 'dashboard/dashboard.html'
    login_url = '/api/user/login/'

    def validate_token(self, request):
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
        else:
            token = request.COOKIES.get('access_token')
            if not token:
                token = request.GET.get('token')
        
        if not token:
            return None, None
        
        try:
            jwt_auth = JWTAuthentication()
            validated_token = jwt_auth.get_validated_token(token)
            user = jwt_auth.get_user(validated_token)
            if not user:
                raise Exception("Invalid user")
            return user, token
        except Exception:
            raise Exception("Invalid user")

    def test_func(self):
        if self.request.GET.get('action') == 'logout':
            return False
            
        user, token = self.validate_token(self.request)
        if not user:
            return False
        
        self.request.user = user
        if self.request.GET.get('token'):
            response = HttpResponseRedirect(self.request.path)
            response.set_cookie(
                'access_token',
                token,
                httponly=True,
                secure=True,
                samesite='Strict',
                max_age=3600
            )
            self.response = response
        return True
    
    def handle_no_permission(self):
        if self.request.headers.get('Accept', '').startswith('application/json'):
            return JsonResponse({'error': 'Unauthorized'}, status=401)
        return HttpResponseRedirect(self.login_url)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user'] = self.request.user
        return context