from django.urls import path
from .views import FileUploadView, get_file_url, get_presigned_url

app_name = 'aws_storage'

urlpatterns = [
    path('upload', FileUploadView.as_view(), name='file-upload'),
    path('get-file-url', get_file_url, name='get-file-url'),
    path('get-presigned-url', get_presigned_url, name='get-presigned-url'),
]
