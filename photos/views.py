from rest_framework import status, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from .models import Photo
from .serializers import PhotoSerializer, PhotoUploadSerializer, PhotoMetadataUpdateSerializer, PhotoListSerializer
from .utils import compress_image, add_watermark, create_in_memory_file
import boto3
from django.conf import settings
from botocore.exceptions import ClientError
import uuid
from io import BytesIO
from django.core.files.uploadedfile import InMemoryUploadedFile


class PhotoViewSet(viewsets.ModelViewSet):
    queryset = Photo.objects.all()
    serializer_class = PhotoSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if self.action == 'list':
            if user.role == 'uploader' and self.request.query_params.get('my_photos', '').lower() == 'true':
                return Photo.objects.filter(uploader=user).order_by('-created_at')
            return Photo.objects.filter(
                title__isnull=False, description__isnull=False, capture_date__isnull=False
            ).exclude(title='').exclude(description='')
        if user.role == 'buyer':
            return Photo.objects.filter(
                title__isnull=False, description__isnull=False, capture_date__isnull=False
            ).exclude(title='').exclude(description='')
        return Photo.objects.filter(uploader=user)

    def get_parser_classes(self):
        if self.action == 'update_metadata':
            return [JSONParser]
        if self.action in ['upload', 'create']:
            return [MultiPartParser, FormParser]
        return [JSONParser, MultiPartParser, FormParser]

    def get_serializer_class(self):
        if self.action == 'list':
            return PhotoListSerializer
        if self.action == 'upload':
            return PhotoUploadSerializer
        if self.action == 'update_metadata':
            return PhotoMetadataUpdateSerializer
        return PhotoSerializer

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True, context={'request': request})
        return Response(serializer.data)

    def perform_create(self, serializer):
        if self.request.user.role != 'uploader':
            raise permissions.PermissionDenied("Only uploaders can upload photos")
        serializer.save(uploader=self.request.user)

    def perform_destroy(self, instance):
        self._delete_from_s3(instance)
        for field in ['original_image', 'compressed_image', 'watermarked_image']:
            img = getattr(instance, field)
            if img:
                img.delete(save=False)
        instance.delete()

    def _delete_from_s3(self, photo):
        if not settings.AWS_ACCESS_KEY_ID or not settings.AWS_SECRET_ACCESS_KEY:
            return
        try:
            s3 = boto3.client('s3',
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_S3_REGION_NAME
            )
            bucket = settings.AWS_STORAGE_BUCKET_NAME
            for url in [photo.original_s3_url, photo.compressed_s3_url, photo.watermarked_s3_url]:
                if url and url.startswith('http'):
                    key = url.split(f'.s3.{settings.AWS_S3_REGION_NAME}.amazonaws.com/')[-1]
                    s3.delete_object(Bucket=bucket, Key=key)
        except Exception:
            pass

    @action(detail=False, methods=['post'], url_path='upload')
    def upload(self, request):
        if request.user.role != 'uploader':
            return Response({'error': 'Only uploaders can upload photos'}, status=status.HTTP_403_FORBIDDEN)

        files = request.FILES.getlist('images')
        if not files:
            return Response({'error': 'No images provided'}, status=status.HTTP_400_BAD_REQUEST)

        uploaded, errors = [], []
        for f in files:
            try:
                content = b''.join(chunk for chunk in f.chunks())
                save_buffer = BytesIO(content)
                save_file = InMemoryUploadedFile(save_buffer, 'original_image', f.name, 'image/jpeg', len(content), None)
                photo = Photo.objects.create(uploader=request.user, original_image=save_file)
                process_buffer = BytesIO(content)
                process_buffer.name = f.name
                self._process_photo(photo, process_buffer)
                photo.refresh_from_db()
                uploaded.append(PhotoSerializer(photo, context={'request': request}).data)
            except Exception as e:
                errors.append(f"Error processing {f.name}: {str(e)}")

        if uploaded:
            return Response({'message': f'Uploaded {len(uploaded)} photo(s)', 'photos': uploaded, 'errors': errors or None}, status=status.HTTP_201_CREATED)
        return Response({'error': 'Failed to upload', 'errors': errors}, status=status.HTTP_400_BAD_REQUEST)

    def _process_photo(self, photo, original_file):
        original_file.seek(0)
        content = original_file.read()
        
        photo.original_s3_url = self._upload_to_s3(BytesIO(content), f'original/{photo.id}_{uuid.uuid4()}.jpg')
        
        compressed = compress_image(BytesIO(content))
        compressed_content = compressed.read()
        photo.compressed_image = create_in_memory_file(BytesIO(compressed_content), f'compressed_{photo.id}.jpg')
        photo.compressed_s3_url = self._upload_to_s3(BytesIO(compressed_content), f'compressed/{photo.id}_{uuid.uuid4()}.jpg')
        
        watermarked = add_watermark(BytesIO(compressed_content))
        watermarked_content = watermarked.read()
        photo.watermarked_image = create_in_memory_file(BytesIO(watermarked_content), f'watermarked_{photo.id}.jpg')
        photo.watermarked_s3_url = self._upload_to_s3(BytesIO(watermarked_content), f'watermarked/{photo.id}_{uuid.uuid4()}.jpg')
        
        photo.save()

    def _upload_to_s3(self, file_obj, key):
        if not settings.AWS_ACCESS_KEY_ID or not settings.AWS_SECRET_ACCESS_KEY:
            return None
        try:
            s3 = boto3.client('s3',
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_S3_REGION_NAME
            )
            file_obj.seek(0)
            s3.upload_fileobj(file_obj, settings.AWS_STORAGE_BUCKET_NAME, key,
                ExtraArgs={"ContentType": "image/jpeg", "ACL": "public-read"})
            return f"https://{settings.AWS_STORAGE_BUCKET_NAME}.s3.{settings.AWS_S3_REGION_NAME}.amazonaws.com/{key}"
        except (ClientError, Exception):
            return None

    @action(detail=True, methods=['patch'], url_path='metadata')
    def update_metadata(self, request, pk=None):
        photo = self.get_object()
        if photo.uploader != request.user:
            return Response({'error': 'You can only update your own photos'}, status=status.HTTP_403_FORBIDDEN)
        serializer = PhotoMetadataUpdateSerializer(photo, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            photo.refresh_from_db()
            return Response(PhotoSerializer(photo, context={'request': request}).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['get'], url_path='download/watermarked')
    def download_watermarked(self, request, pk=None):
        try:
            photo = Photo.objects.get(pk=pk)
        except Photo.DoesNotExist:
            return Response({'error': 'Photo not found'}, status=status.HTTP_404_NOT_FOUND)
        
        if request.user.role == 'buyer' and not photo.is_visible_to_buyers:
            return Response({'error': 'Photo metadata incomplete'}, status=status.HTTP_404_NOT_FOUND)
        if request.user.role == 'uploader' and photo.uploader != request.user and not photo.is_visible_to_buyers:
            return Response({'error': 'Access denied'}, status=status.HTTP_403_FORBIDDEN)

        url = photo.watermarked_s3_url or (request.build_absolute_uri(photo.watermarked_image.url) if photo.watermarked_image else None)
        url = url or photo.compressed_s3_url or (request.build_absolute_uri(photo.compressed_image.url) if photo.compressed_image else None)
        
        if url:
            return Response({'download_url': url})
        return Response({'error': 'Not available'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['get'], url_path='download/hq')
    def download_hq(self, request, pk=None):
        try:
            photo = Photo.objects.get(pk=pk)
        except Photo.DoesNotExist:
            return Response({'error': 'Photo not found'}, status=status.HTTP_404_NOT_FOUND)
        
        if request.user.role == 'buyer' and not photo.is_visible_to_buyers:
            return Response({'error': 'Photo metadata incomplete'}, status=status.HTTP_404_NOT_FOUND)
        if request.user.role == 'uploader' and photo.uploader != request.user and not photo.is_visible_to_buyers:
            return Response({'error': 'Access denied'}, status=status.HTTP_403_FORBIDDEN)

        url = photo.original_s3_url or (request.build_absolute_uri(photo.original_image.url) if photo.original_image else None)
        
        if url:
            return Response({'download_url': url})
        return Response({'error': 'Not available'}, status=status.HTTP_404_NOT_FOUND)
