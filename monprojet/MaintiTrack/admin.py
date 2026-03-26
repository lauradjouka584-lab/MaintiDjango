from django.contrib import admin
from .models import  Employe, Client, Ordinateur, Imprimante, FicheDecharge, Paiement,Diagnostic, Devi,Piece, Panne,FicheRestitution, Equipement,Reparation


# Register your models here.

admin.site.site_header = "Tableau de bord du Directeur"
admin.site.site_title = "MaintiTrack"
admin.site.index_title = "Bienvenue dans le système de gestion de suivi e maintenance"


@admin.register(Employe)
class EmployeAdmin(admin.ModelAdmin):
    list_display = ["get_nom_complet", "matricule", "role"]
    
@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ['name', 'prenom', 'telephone', 'quartier','created_at']
    list_filter = ['name', 'prenom', 'created_at']
    search_fields = ['name', 'telephone','quartier']

@admin.register(Equipement)
class EquipementAdmin(admin.ModelAdmin):
    list_display = ['numSerie','client', 'marque', 'typeEquipement', 'register_at']

@admin.register(Ordinateur)
class OrdinateurAdmin(admin.ModelAdmin):
    list_display = ( 'cpu', 'se', 'ram', 'disque')

@admin.register(Imprimante)
class ImprimanteAdmin(admin.ModelAdmin):
    list_display = ('connectivite', 'technologie')

@admin.register(FicheDecharge)
class FicheDechargeAdmin(admin.ModelAdmin):
    list_display = ('numDecharge','description', 'dateJour', 'dateRdv', 'statut')
    search_fields = ('description',)
admin.site.register(Diagnostic)
admin.site.register(Piece)
admin.site.register(Panne)
admin.site.register(Paiement)
admin.site.register(Devi)
admin.site.register(Reparation)
admin.site.register(FicheRestitution)

