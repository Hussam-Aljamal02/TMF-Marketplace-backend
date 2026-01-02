from django.db import models
from accounts.models import User


class Photo(models.Model):
    uploader = models.ForeignKey(User, on_delete=models.CASCADE, related_name='photos')
    original_image = models.ImageField(upload_to='photos/original/')
    compressed_image = models.ImageField(upload_to='photos/compressed/', null=True, blank=True)
    watermarked_image = models.ImageField(upload_to='photos/watermarked/', null=True, blank=True)
    title = models.CharField(max_length=200, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    capture_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    original_s3_url = models.URLField(null=True, blank=True)
    compressed_s3_url = models.URLField(null=True, blank=True)
    watermarked_s3_url = models.URLField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title or 'Untitled'} by {self.uploader.username}"

    @property
    def has_complete_metadata(self):
        return bool(self.title and self.description and self.capture_date)

    @property
    def is_visible_to_buyers(self):
        return self.has_complete_metadata
