from django.urls import path
from .views import *

urlpatterns = [
    path('rus/', LendingRusListView.as_view(), name='rus'),
    path('kaz/', LendingKazListView.as_view(), name='kaz'),
]