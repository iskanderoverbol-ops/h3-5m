from django.urls import path
from . import views

urlpatterns = [
    path('developers/', views.DeveloperListCreateAPIView.as_view()),
    path('developers/<int:id>/', views.DeveloperDetailAPIView.as_view()),
]