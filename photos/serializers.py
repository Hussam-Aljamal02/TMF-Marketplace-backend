from rest_framework import serializers
from .models import Photo
from accounts.serializers import UserSerializer


class PhotoSerializer(serializers.ModelSerializer):
    uploader = UserSerializer(read_only=True)
    has_complete_metadata = serializers.BooleanField(read_only=True)
    is_visible_to_buyers = serializers.BooleanField(read_only=True)

    class Meta:
        model = Photo
        fields = (
            'id', 'uploader', 'original_image', 'compressed_image', 'watermarked_image',
            'title', 'description', 'capture_date', 'created_at', 'updated_at',
            'original_s3_url', 'compressed_s3_url', 'watermarked_s3_url',
            'has_complete_metadata', 'is_visible_to_buyers'
        )
        read_only_fields = (
            'id', 'uploader', 'compressed_image', 'watermarked_image',
            'created_at', 'updated_at', 'original_s3_url', 'compressed_s3_url',
            'watermarked_s3_url', 'has_complete_metadata', 'is_visible_to_buyers'
        )


class PhotoUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Photo
        fields = ('original_image', 'title', 'description', 'capture_date')


class PhotoMetadataUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Photo
        fields = ('title', 'description', 'capture_date')

    def validate(self, attrs):
        instance = self.instance
        for field in ['title', 'description', 'capture_date']:
            value = attrs.get(field) or (getattr(instance, field, None) if instance else None)
            if not value or (isinstance(value, str) and not value.strip()):
                raise serializers.ValidationError(f"Missing required field: {field}")
        return attrs

    def validate_title(self, value):
        if value and isinstance(value, str) and not value.strip():
            raise serializers.ValidationError("Title cannot be empty")
        return value

    def validate_description(self, value):
        if value and isinstance(value, str) and not value.strip():
            raise serializers.ValidationError("Description cannot be empty")
        return value

    def save(self, **kwargs):
        for field in ['title', 'description']:
            if field in self.validated_data and isinstance(self.validated_data[field], str):
                self.validated_data[field] = self.validated_data[field].strip()
        return super().save(**kwargs)


class PhotoListSerializer(serializers.ModelSerializer):
    uploader_username = serializers.CharField(source='uploader.username', read_only=True)
    preview_url = serializers.SerializerMethodField()
    has_complete_metadata = serializers.BooleanField(read_only=True)
    is_visible_to_buyers = serializers.BooleanField(read_only=True)

    class Meta:
        model = Photo
        fields = (
            'id', 'uploader_username', 'title', 'description', 'capture_date',
            'compressed_s3_url', 'watermarked_s3_url', 'original_s3_url',
            'preview_url', 'has_complete_metadata', 'is_visible_to_buyers', 'created_at'
        )

    def get_preview_url(self, obj):
        if obj.watermarked_s3_url:
            return obj.watermarked_s3_url
        if obj.compressed_s3_url:
            return obj.compressed_s3_url
        if obj.original_s3_url:
            return obj.original_s3_url
        request = self.context.get('request')
        if request:
            if obj.watermarked_image:
                return request.build_absolute_uri(obj.watermarked_image.url)
            if obj.compressed_image:
                return request.build_absolute_uri(obj.compressed_image.url)
            if obj.original_image:
                return request.build_absolute_uri(obj.original_image.url)
        return None
