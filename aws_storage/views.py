import os
import uuid
import boto3
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny

class S3Service:
    """Сервис для работы с AWS S3"""
    
    def __init__(self):
        self.s3_client = boto3.client(
            's3',
            region_name=os.getenv('AWS_REGION', 'eu-central-1'),
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY')
        )
        self.bucket_name = os.getenv('S3_BUCKET_NAME')
    
    def upload_file(self, file_data, file_name, content_type):
        """Загрузить файл в S3"""
        try:
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=file_name,
                Body=file_data,
                ContentType=content_type
            )
            return True
        except Exception as e:
            print(f"Error uploading file to S3: {e}")
            return False
    
    def get_file_url(self, file_key):
        """Получить URL файла"""
        try:
            region = os.getenv('AWS_REGION', 'eu-central-1')
            url = f"https://{self.bucket_name}.s3.{region}.amazonaws.com/{file_key}"
            return url
        except Exception as e:
            print(f"Error getting file URL: {e}")
            return None
    
    def generate_presigned_url(self, file_key, expiration=3600):
        """Сгенерировать временную ссылку на файл"""
        try:
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket_name, 'Key': file_key},
                ExpiresIn=expiration
            )
            return url
        except Exception as e:
            print(f"Error generating presigned URL: {e}")
            return None

s3_service = S3Service()

class FileUploadView(APIView):
    """API для загрузки файлов в S3"""
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [AllowAny]
    
    @swagger_auto_schema(
        operation_description="Upload file to S3",
        manual_parameters=[
            openapi.Parameter(
                'file',
                openapi.IN_FORM,
                description="File to upload",
                type=openapi.TYPE_FILE,
                required=True
            )
        ],
        responses={
            200: openapi.Response(
                description="File uploaded successfully",
                examples={
                    "application/json": {
                        "message": "Файл успешно загружен",
                        "key": "uuid-filename.ext"
                    }
                }
            ),
            400: openapi.Response(description="Bad request"),
            500: openapi.Response(description="Internal server error")
        },
        tags=['AWS']
    )
    def post(self, request):
        try:
            file_obj = request.FILES.get('file')
            
            if not file_obj:
                return Response(
                    {"error": "Файл не предоставлен"}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Генерируем уникальное имя файла
            file_extension = os.path.splitext(file_obj.name)[1]
            unique_filename = f"{uuid.uuid4()}{file_extension}"
            
            # Загружаем файл в S3
            success = s3_service.upload_file(
                file_data=file_obj.read(),
                file_name=unique_filename,
                content_type=file_obj.content_type
            )
            
            if success:
                return Response({
                    "message": "Файл успешно загружен",
                    "key": unique_filename
                }, status=status.HTTP_200_OK)
            else:
                return Response(
                    {"error": "Ошибка при загрузке файла"}, 
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
                
        except Exception as e:
            return Response(
                {"error": f"Внутренняя ошибка: {str(e)}"}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

@swagger_auto_schema(
    method='get',
    operation_description="Get signed file URL",
    manual_parameters=[
        openapi.Parameter(
            'key',
            openapi.IN_QUERY,
            description="File key in S3",
            type=openapi.TYPE_STRING,
            required=True
        )
    ],
    responses={
        200: openapi.Response(
            description="File URL generated successfully",
            examples={
                "application/json": {
                    "url": "https://bucket-name.s3.region.amazonaws.com/file-key"
                }
            }
        ),
        400: openapi.Response(description="Bad request"),
        500: openapi.Response(description="Internal server error")
    },
    tags=['AWS']
)
@api_view(['GET'])
@csrf_exempt
def get_file_url(request):
    """Получить URL файла по ключу"""
    try:
        file_key = request.query_params.get('key')
        
        if not file_key:
            return Response(
                {"error": "Отсутствует параметр key"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Получаем URL файла
        file_url = s3_service.get_file_url(file_key)
        
        if file_url:
            return Response({"url": file_url}, status=status.HTTP_200_OK)
        else:
            return Response(
                {"error": "Ошибка при формировании URL"}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
            
    except Exception as e:
        return Response(
            {"error": f"Внутренняя ошибка: {str(e)}"}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@swagger_auto_schema(
    method='get',
    operation_description="Get presigned file URL",
    manual_parameters=[
        openapi.Parameter(
            'key',
            openapi.IN_QUERY,
            description="File key in S3",
            type=openapi.TYPE_STRING,
            required=True
        ),
        openapi.Parameter(
            'expiration',
            openapi.IN_QUERY,
            description="URL expiration time in seconds (default: 3600)",
            type=openapi.TYPE_INTEGER,
            required=False
        )
    ],
    responses={
        200: openapi.Response(
            description="Presigned URL generated successfully",
            examples={
                "application/json": {
                    "url": "https://bucket-name.s3.region.amazonaws.com/file-key?signature=..."
                }
            }
        ),
        400: openapi.Response(description="Bad request"),
        500: openapi.Response(description="Internal server error")
    },
    tags=['AWS']
)
@api_view(['GET'])
@csrf_exempt
def get_presigned_url(request):
    """Получить временную ссылку на файл"""
    try:
        file_key = request.query_params.get('key')
        expiration = request.query_params.get('expiration', 3600)
        
        if not file_key:
            return Response(
                {"error": "Отсутствует параметр key"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            expiration = int(expiration)
        except ValueError:
            expiration = 3600
        
        # Генерируем временную ссылку
        presigned_url = s3_service.generate_presigned_url(file_key, expiration)
        
        if presigned_url:
            return Response({"url": presigned_url}, status=status.HTTP_200_OK)
        else:
            return Response(
                {"error": "Ошибка при формировании временной ссылки"}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
            
    except Exception as e:
        return Response(
            {"error": f"Внутренняя ошибка: {str(e)}"}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
