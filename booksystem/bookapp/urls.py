from django.urls import path
from . import views

urlpatterns = [
    path('', views.home_view, name='home'),
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('upload/', views.upload_book_view, name='upload_book'),
    path('request/send/<int:book_id>/', views.send_request_view, name='send_request'),
    path('requests/', views.manage_requests_view, name='manage_requests'),
    path('request/approve/<int:request_id>/', views.approve_request_view, name='approve_request'),
    path('notifications/', views.notifications_view, name='notifications'),
]
