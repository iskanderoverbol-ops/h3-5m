import logging
import hashlib
from decimal import Decimal, InvalidOperation

from django.core.cache import cache
from django.db.models import Prefetch
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import filters, status, viewsets
from rest_framework.generics import GenericAPIView
from rest_framework.mixins import CreateModelMixin, ListModelMixin
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from rest_framework.views import APIView

from .models import Developer, Game, Platform, Note, Review
from .permissions import IsEditorOrReadOnly, IsOwner
from .serializers import (
    DeveloperSerializer, GameSerializer, NoteSerializer, ReviewSerializer
)

logger = logging.getLogger(__name__)
CACHE_TTL = 60


def cached_response(request, get_response):
    cache_key = "games-api:" + hashlib.md5(
        request.get_full_path().encode("utf-8")
    ).hexdigest()
    cached_data = cache.get(cache_key)
    if cached_data is not None:
        return Response(cached_data)

    response = get_response()
    if response.status_code == status.HTTP_200_OK:
        cache.set(cache_key, response.data, CACHE_TTL)
    return response


def invalidate_games_cache():
    cache.clear()


def games_plain_django(request):
    data = list(Game.objects.values("id", "title", "genre", "rating", "released"))
    return JsonResponse(data, safe=False)


class HelloAPIView(APIView):
    def get(self, request):
        return Response({"message": "Hello, DRF!", "status": "It works on my machine"})


class GameViewSet(viewsets.ModelViewSet):
    permission_classes = [IsEditorOrReadOnly]
    serializer_class = GameSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["title", "genre", "developer__name"]
    ordering_fields = ["title", "rating", "released", "created_at"]
    ordering = ["-created_at", "-id"]

    def get_queryset(self):
        queryset = Game.objects.select_related("developer").prefetch_related(
            Prefetch("platforms", queryset=Platform.objects.order_by("name"))
        )
        genre = self.request.query_params.get("genre")
        developer_id = self.request.query_params.get("developer")
        platform_id = self.request.query_params.get("platform")
        if genre:
            queryset = queryset.filter(genre=genre)
        if developer_id:
            queryset = queryset.filter(developer_id=developer_id)
        if platform_id:
            queryset = queryset.filter(platforms__id=platform_id)

        min_rating = self.request.query_params.get("min_rating")
        max_rating = self.request.query_params.get("max_rating")
        if min_rating is not None or max_rating is not None:
            try:
                min_value = Decimal(min_rating) if min_rating is not None else None
                max_value = Decimal(max_rating) if max_rating is not None else None
            except InvalidOperation:
                raise ValidationError({"rating": "Укажите число от 0 до 10."})

            if any(value is not None and not value.is_finite() for value in (min_value, max_value)):
                raise ValidationError({"rating": "Укажите конечное число от 0 до 10."})
            if any(value is not None and not Decimal("0") <= value <= Decimal("10")
                   for value in (min_value, max_value)):
                raise ValidationError({"rating": "Рейтинг должен быть от 0 до 10."})
            if min_value is not None and max_value is not None and min_value > max_value:
                raise ValidationError({"rating": "min_rating не может быть больше max_rating."})

            if min_value is not None:
                queryset = queryset.filter(rating__gte=min_value) # GTE — Greater Than or Equal
            if max_value is not None:
                queryset = queryset.filter(rating__lte=max_value) # LTE — Less Than or Equal
        return queryset.distinct()

    def list(self, request, *args, **kwargs):
        return cached_response(request, lambda: super(GameViewSet, self).list(request, *args, **kwargs))

    def retrieve(self, request, *args, **kwargs):
        return cached_response(request, lambda: super(GameViewSet, self).retrieve(request, *args, **kwargs))

    def perform_create(self, serializer):
        serializer.save()
        logger.info("Создана игра")
        invalidate_games_cache()

    def perform_update(self, serializer):
        serializer.save()
        invalidate_games_cache()

    def perform_destroy(self, instance):
        instance.delete()
        invalidate_games_cache()


class DeveloperGameViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = GameSerializer

    def get_queryset(self):
        return Game.objects.filter(developer_id=self.kwargs["developer_pk"]).select_related(
            "developer"
        ).prefetch_related(
            Prefetch("platforms", queryset=Platform.objects.order_by("name"))
        )

    def list(self, request, *args, **kwargs):
        return cached_response(request, lambda: super(DeveloperGameViewSet, self).list(request, *args, **kwargs))
class DeveloperListCreateAPIView(GenericAPIView):
    queryset = Developer.objects.all()
    serializer_class = DeveloperSerializer

    def get(self, request):
        developers = self.get_queryset()
        serializer = self.get_serializer(developers, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class DeveloperDetailAPIView(GenericAPIView):
    queryset = Developer.objects.all()
    serializer_class = DeveloperSerializer

    def get_developer(self, id):
        try:
            return Developer.objects.get(id=id)
        except Developer.DoesNotExist:
            return None

    def get(self, request, id):
        developer = self.get_developer(id)
        if developer is None:
            return Response(
                {'detail': 'Developer not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        serializer = self.get_serializer(developer)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def put(self, request, id):
        developer = self.get_developer(id)
        if developer is None:
            return Response(
                {'detail': 'Developer not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        serializer = self.get_serializer(developer, data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    def patch(self, request, id):
        developer = self.get_developer(id)
        if developer is None:
            return Response(
                {'detail': 'Developer not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        serializer = self.get_serializer(developer, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request, id):
        developer = self.get_developer(id)
        if developer is None:
            return Response(
                {'detail': 'Developer not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        developer.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class PlatformGameListAPIView(ListModelMixin, GenericAPIView):
    serializer_class = GameSerializer

    def get_queryset(self):
        platform_id = self.kwargs["platform_id"]
        return (
            Game.objects.filter(platforms__id=platform_id)
            .select_related("developer")
            .prefetch_related("platforms")
            .distinct()
        )

    def get(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)

@extend_schema(tags=["Заметки"])
@extend_schema_view(
    list=extend_schema(summary="Список моих заметок"),
    retrieve=extend_schema(summary="Одна моя заметка"),
    create=extend_schema(summary="Создать заметку к игре"),
    update=extend_schema(summary="Полностью изменить заметку"),
    partial_update=extend_schema(summary="Изменить часть полей заметки"),
    destroy=extend_schema(summary="Удалить заметку"),
)
class NoteViewSet(viewsets.ModelViewSet):
    serializer_class = NoteSerializer
    permission_classes = [IsAuthenticated, IsOwner]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Note.objects.none()

        queryset = Note.objects.filter(owner=self.request.user).select_related("game")
        game_id = self.request.query_params.get("game")
        if game_id and game_id.isdigit():
            queryset = queryset.filter(game_id=game_id)
        return queryset

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)