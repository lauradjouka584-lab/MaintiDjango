from rest_framework import serializers
from .models import Reparation, FicheRestitution

class ReparationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reparation
        fields = '__all__'
        
class FicheRestitutionSerializer(serializers.ModelSerializer):
    class Meta:
        model =FicheRestitution
        fields = '__all__'