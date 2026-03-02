from django.shortcuts import render
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny
from .models import *
from .serializers import *


class LendingRusListView(ListAPIView):
    queryset = Lending.objects.all()
    serializer_class = LendingRusSerializer
    permission_classes = [AllowAny]

    def list(self, request, *args, **kwargs):
        print ('LendingRusListView Вызван') 
        return super().list(request, *args, **kwargs)


class LendingKazListView(ListAPIView):
    queryset = Lending.objects.all()
    serializer_class = LendingKazSerializer
    permission_classes = [AllowAny]