from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import TokenAuthentication, SessionAuthentication
from rest_framework.pagination import PageNumberPagination
from django.db.models import Q
from django.shortcuts import get_object_or_404

from .models import Article, Newsletter, Publisher, User
from .serializers import ArticleSerializer, NewsletterSerializer, PublisherSerializer


class StandardResultsSetPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class SubscribedArticlesAPIView(APIView):
    authentication_classes = [TokenAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]
    pagination_class = StandardResultsSetPagination
    
    def get(self, request):
        user = request.user
        subscribed_publishers = user.publisher_subscriptions.all()
        subscribed_journalists = user.journalist_subscriptions.all()
        articles = Article.objects.filter(is_approved=True).filter(
            Q(publisher__in=subscribed_publishers) | Q(author__in=subscribed_journalists)
        ).select_related('author', 'publisher', 'approved_by').order_by('-created_at')
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(articles, request)
        if page is not None:
            serializer = ArticleSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)
        serializer = ArticleSerializer(articles, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class PublisherArticlesAPIView(APIView):
    authentication_classes = [TokenAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]
    pagination_class = StandardResultsSetPagination
    
    def get(self, request, pk):
        publisher = get_object_or_404(Publisher, pk=pk)
        articles = Article.objects.filter(
            publisher=publisher, is_approved=True
        ).select_related('author', 'publisher', 'approved_by').order_by('-created_at')
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(articles, request)
        if page is not None:
            serializer = ArticleSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)
        serializer = ArticleSerializer(articles, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class JournalistArticlesAPIView(APIView):
    authentication_classes = [TokenAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]
    pagination_class = StandardResultsSetPagination
    
    def get(self, request, pk):
        journalist = get_object_or_404(User, pk=pk, role=User.Role.JOURNALIST)
        articles = Article.objects.filter(
            author=journalist, is_approved=True
        ).select_related('author', 'publisher', 'approved_by').order_by('-created_at')
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(articles, request)
        if page is not None:
            serializer = ArticleSerializer(page, many=True)
            return paginator.get_paginated_response(serializer.data)
        serializer = ArticleSerializer(articles, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class PublisherListAPIView(APIView):
    authentication_classes = [TokenAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        publishers = Publisher.objects.all().order_by('name')
        serializer = PublisherSerializer(publishers, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
