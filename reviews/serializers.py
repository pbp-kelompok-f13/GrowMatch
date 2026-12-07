from rest_framework import serializers
from main.models import PlantReview

class PlantReviewSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = PlantReview
        fields = [
            'id',
            'plant',
            'user',
            'username',
            'rating',
            'comment', 
            'created_at', 
            'updated_at',
            ]
        read_only_fields = [
            'id', 
            'plant', 
            'user', 
            'created_at',
            'updated_at',
            ]
            
