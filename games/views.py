import logging
import hashlib
from decimal import Decimal, InvalidOperation

from django.core.cache import cache
from django.db.models import Prefetch
from django.http import JsonResponse
from rest_framework import filters, status, viewsets
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from rest_framework.views import APIView

from .models import Developer, Game, Platform
from .serializers import DeveloperSerializer, GameSerializer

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