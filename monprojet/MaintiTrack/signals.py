from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Employe
from django.contrib.auth.models import Group

@receiver(post_save, sender=Employe)
def add_employe_group(sender, instance, created, **kwargs):
    if created and hasattr(instance, "role"):
        if instance.est_technicien():
            group = Group.objects.get(name="Technicien")
            instance.user.groups.add(group)
        elif instance.est_receptionniste():
            group = Group.objects.get(name="Receptionniste")
            instance.user.groups.add(group)
        elif instance.est_comptable():
            group = Group.objects.get(name="Comptable")
            instance.user.groups.add(group)
