from django.urls import include, path
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register("games", views.GameViewSet, basename="game")
router.register("notes", views.NoteViewSet, basename="note")
router.register(
    r"developers/(?P<developer_pk>\d+)/games",
    views.DeveloperGameViewSet,
    basename="developer-games",
)

urlpatterns = [
    path('plain/',  views.games_plain_django),
    path('hello/',  views.HelloAPIView.as_view()),
    path('developers/', views.DeveloperListCreateAPIView.as_view()),
    path('developers/<int:id>/', views.DeveloperDetailAPIView.as_view()),
    path('platforms/<int:platform_id>/games/', views.PlatformGameListAPIView.as_view()),
    path('',        include(router.urls)),
]