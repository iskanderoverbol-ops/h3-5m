from rest_framework import serializers
from .models import Game, Developer, Platform, Note, Review

class DeveloperSerializer(serializers.ModelSerializer):

    class Meta:
        model = Developer

        fields = [
            "id",
            "name",
            "country",
            "founded_year",
        ]

class PlatformSerializer(serializers.ModelSerializer):

    class Meta:
        model = Platform

        fields = [
            "id",
            "name",
            "manufacturer",
        ]

class GameSerializer(serializers.ModelSerializer):

    developer = DeveloperSerializer(read_only=True)

    platforms = PlatformSerializer(
        many=True,
        read_only=True
    )

    developer_id = serializers.PrimaryKeyRelatedField(
        source="developer",
        queryset=Developer.objects.all(),
        write_only=True,
        required=False,
        allow_null=True
    )

    platform_ids = serializers.PrimaryKeyRelatedField(
        source="platforms",
        queryset=Platform.objects.all(),
        many=True,
        write_only=True,
        required=False
    )

    class Meta:
        model = Game

        fields = [
            "id",
            "title",
            "genre",
            "rating",
            "released",
            "developer",
            "developer_id",
            "platforms",
            "platform_ids",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
        ]

class NoteSerializer(serializers.ModelSerializer):
    owner = serializers.ReadOnlyField(source="owner.username")
    game_title = serializers.CharField(source="game.title", read_only=True)

    class Meta:
        model = Note

        fields = [
            "id",
            "text",
            "game",
            "game_title",
            "owner",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def validate_text(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Текст заметки не может быть пустым.")
        return value

class ReviewSerializer(serializers.ModelSerializer):

    class Meta:
        model = Review

        fields = [
            "id",
            "game",
            "text",
            "rating",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "game",
            "created_at",
        ]