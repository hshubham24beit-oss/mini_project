from django.urls import path
from . import views

app_name = 'news'

urlpatterns = [
    path('', views.home, name='home'),                           # root homepage
    path('category/<slug:slug>/', views.category_news, name='category'),
    path('subscribe/', views.subscribe, name='subscribe'),
    path('article/<int:id>/', views.news_detail, name='news-detail'),
]
