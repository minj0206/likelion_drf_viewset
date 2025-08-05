from django.shortcuts import render

# Create your views here.
# project > post > views.py > post_list_create

from rest_framework.response import Response
from rest_framework.decorators import api_view, action


from .models import Post, Comment, Tag
from .serializers import PostListSerializer, PostSerializer, TagSerializer, CommentSerializer

from django.shortcuts import get_object_or_404
from rest_framework import viewsets, mixins, status
import re


class PostViewSet(viewsets.ModelViewSet):
    queryset = Post.objects.all()

    @action(detail=False, methods=['get'], url_path='top3')
    def top3(self, request):
        top_posts = Post.objects.order_by('-likes')[:3] 
        serializer = self.get_serializer(top_posts, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    def get_serializer_class(self):
        if self.action == "list":
            return PostListSerializer
        return PostSerializer

    @action(detail=True, methods=['post'])
    def like(self, request, pk=None):
        post = self.get_object()
        post.likes += 1
        post.save()
        return Response({'message': '좋아요 +1', 'likes': post.likes}, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def dislike(self, request, pk=None):
        post = self.get_object()
        if post.likes > 0:
            post.likes -= 1
            post.save()
        return Response({'message': '좋아요 -1', 'likes': post.likes}, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)

        post = serializer.instance
        self.handle_tags(post)

        return Response(serializer.data)

    def perform_update(self, serializer):
        post =serializer.save()
        post.tags.clear()
        self.handle_tags(post)

    def handle_tags(self, post):
        words =  re.split(r'[\s,]+', post.content.strip())
        tag_list = []
        for w in words:
            if len(w) > 0:
                if w[0] == '#':
                    tag_list.append(w[1:])
        for t in tag_list:
            tag, _ = Tag.objects.get_or_create(name=t)
            post.tags.add(tag)
        post.save()

class CommentViewSet(viewsets.GenericViewSet, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, mixins.DestroyModelMixin):
    queryset = Comment.objects.all()
    serializer_class = CommentSerializer

class PostCommentViewSet(viewsets.GenericViewSet, mixins.ListModelMixin, mixins.CreateModelMixin):
    serializer_class = CommentSerializer

    def get_queryset(self):
        post=self.kwargs.get("post_id")
        queryset=Comment.objects.filter(post_id=post)
        return queryset

    def create(self, request, post_id=None):
        post = get_object_or_404(Post, id=post_id)
        serializer=self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(post=post)
        return Response(serializer.data)

class TagViewSet(viewsets.GenericViewSet, mixins.RetrieveModelMixin):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    lookup_field = "name"
    lookup_url_kwarg="tags_name"

    def retrieve(self, request, *args, **kwargs):
        tags_name = kwargs.get("tags_name")
        tags= get_object_or_404(Tag, name=tags_name)
        posts=Post.objects.filter(tags=tags)
        serializer=PostSerializer(posts, many=True)
        return Response (serializer.data)






