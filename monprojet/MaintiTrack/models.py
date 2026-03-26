from django.db import models
import uuid  # génère des identifiants uniques (utilisé pour le matricule)
from django.core.exceptions import ValidationError  # permet de lever des erreurs de validation dans clean()
from djmoney.models.fields import MoneyField  # champ spécial pour stocker des montants avec devise
from django.utils import timezone  # fournit la date/heure actuelle compatible avec Django
from phonenumber_field.modelfields import PhoneNumberField  # champ qui valide automatiquement les numéros de téléphone
from django.conf import settings  # permet d'accéder au paramètre AUTH_USER_MODEL du projet


# ===========================================================================
# EMPLOYE
# ===========================================================================

class Employe(models.Model):
    # related_name → permet d'accéder au profil depuis l'objet user : user.employe_profile
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='employe_profile'
    )
    matricule = models.CharField(max_length=20, blank=True, unique=True)
    photo = models.ImageField(upload_to='users/images/%Y/%m/%d', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    ROLE_CHOICES = (
        ('technicien', 'Technicien'),
        ('receptionniste', 'Receptionniste'),
        ('comptable', 'Comptable'),
        ('directeur', 'Directeur'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)

    def __str__(self):
        return self.user.username

    def save(self, *args, **kwargs):
        # On surcharge save() pour générer automatiquement le matricule s'il est vide
        # uuid4() génère un identifiant aléatoire ; on prend les 10 premiers caractères en majuscules
        if not self.matricule:
            self.matricule = str(uuid.uuid4()).replace('-', '').upper()[:10]
        return super().save(*args, **kwargs)

    # Méthodes métier utilisées dans views.py pour vérifier le rôle de l'employé
    def est_technicien(self):
        return self.role == 'technicien'

    def est_comptable(self):
        return self.role == 'comptable'

    def est_receptionniste(self):
        return self.role == 'receptionniste'

    def get_nom_complet(self):
        return f"{self.user.first_name} {self.user.last_name}".strip() or self.user.username

    class Meta:
        permissions = [
            ("can_manage_accounts", "Peut ajouter, modifier ou supprimer un compte"),
            ("can_view_employee_profiles", "Peut consulter les profils des employés"),
            ("can_edit_employee_roles", "Peut modifier le rôle d'un employé"),
        ]


# ===========================================================================
# CLIENT
# ===========================================================================

class Client(models.Model):
    name = models.CharField(max_length=50, default="SFC")
    prenom = models.CharField(max_length=50, default="inconnu")
    receptionniste = models.ForeignKey(
        Employe,
        on_delete=models.CASCADE,
        limit_choices_to={'role': 'receptionniste'},
        default=1
    )
    telephone = PhoneNumberField(unique=True, region='CM')
    quartier = models.CharField(max_length=50)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.prenom} - {self.telephone}"

    def get_nom_complet(self):
        return f"{self.name} {self.prenom}"

    def get_nombre_equipements(self):
        return self.equipement_set.count() # Créé automatiquement par django pour qu'un Foreign key puisse accéder à tous ses éléments dans la classe où il est étranger

    class Meta:
        permissions = [
            ("can_register_client", "Peut enregistrer un client"),
            ("can_view_client", "Peut consulter la liste des clients"),
        ]


# ===========================================================================
# EQUIPEMENT
# ===========================================================================

class Equipement(models.Model):
    receptionniste = models.ForeignKey(
        'Employe',
        on_delete=models.CASCADE,
        limit_choices_to={'role': 'receptionniste'}
    )
    client = models.ForeignKey('Client', on_delete=models.CASCADE)
    marque = models.CharField(max_length=50, blank=False)
    numSerie = models.CharField(max_length=100, unique=True, default="FOGET")

    TYPE_CHOICES = [
        ('Ordinateur', 'Ordinateur'),
        ('Imprimante', 'Imprimante'),
    ]
    typeEquipement = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        blank=False,
        default='Ordinateur'
    )
    register_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.marque} - {self.typeEquipement} ({self.client.name})"

    def est_ordinateur(self):
        return self.typeEquipement == 'Ordinateur'

    def est_imprimante(self):
        return self.typeEquipement == 'Imprimante'

    def clean(self):
        # clean() est appelé lors de la validation du formulaire (et via full_clean())
        super().clean()
        # On cherche si un équipement identique existe déjà en base
        equipements_existants = Equipement.objects.filter(
            client=self.client,
            marque=self.marque,
            numSerie=self.numSerie,
            typeEquipement=self.typeEquipement
        )
        # En mode modification (l'objet a déjà un pk), on s'exclut de la recherche
        if self.pk:
            equipements_existants = equipements_existants.exclude(pk=self.pk)

        if equipements_existants.exists():
            raise ValidationError({
                'marque': f"Un équipement {self.marque} ({self.typeEquipement}) "
                          f"est déjà enregistré pour {self.client.name}."
            })

    class Meta:
        # Contrainte d'unicité composite : un même client ne peut pas avoir deux fois le même équipement
        unique_together = ('client', 'marque', 'numSerie', 'typeEquipement')
        verbose_name = "Équipement"
        verbose_name_plural = "Équipements"
        permissions = [
            ("can_add_equipement", "Peut enregistrer un équipement"),
            ("can_edit_equipement", "Peut modifier un équipement"),
            ("can_delete_equipement", "Peut supprimer un équipement"),
            ("can_view_equipement", "Peut consulter les équipements"),
        ]


# ===========================================================================
# ORDINATEUR
# ===========================================================================
class Ordinateur(models.Model):
    # OneToOneField → un équipement ne peut avoir qu'un seul profil ordinateur
    equipement = models.OneToOneField(Equipement, on_delete=models.CASCADE)
    cpu = models.CharField(max_length=50)
    se = models.CharField(max_length=50)
    ram = models.IntegerField(default=0)

    DISK_CHOICES = [
        ('SSD', 'SolidDisk'),
        ('HDD', 'HardDisk'),
    ]
    disque = models.CharField(max_length=20, choices=DISK_CHOICES, blank=False, default='HDD')


# ===========================================================================
# IMPRIMANTE
# ===========================================================================
class Imprimante(models.Model):
    # OneToOneField → un équipement ne peut avoir qu'un seul profil imprimante
    equipement = models.OneToOneField(Equipement, on_delete=models.CASCADE)
    connectivite = models.CharField(max_length=20)  # ex : USB, WiFi, Ethernet

    TECHNOLOGY_CHOICES = [
        ('Jetencre', 'Jet d\'encre'),
        ('Matricielle', 'Matricielle'),
        ('Laser', 'Laser'),
    ]
    technologie = models.CharField(max_length=20, choices=TECHNOLOGY_CHOICES, blank=False, default='Laser')


# ===========================================================================
# PANNE
# ===========================================================================
class Panne(models.Model):
    libelle = models.CharField(max_length=100)
    
    def __str__(self):
            return self.libelle

    

# ===========================================================================
# FICHE DE DECHARGE
# ===========================================================================

class FicheDecharge(models.Model):
    numDecharge = models.AutoField(primary_key=True)
    equipement = models.ForeignKey(Equipement, on_delete=models.CASCADE)
    panne = models.ForeignKey(
        Panne,
        on_delete=models.SET_NULL, null=True, blank=True
    )
    description = models.TextField()
    dateJour = models.DateTimeField(auto_now_add=True)  # date de réception, renseignée automatiquement

    STATUT_CHOICES = [
        ('en_attente', 'En attente'),
        ('en_cours', 'En cours'),
        ('terminee', 'Terminée'),
    ]
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='en_attente')
    dateRdv = models.DateTimeField()

    def __str__(self):
        return f"Fiche N°{self.numDecharge} - {self.description[:30]} - {self.statut}"
    def est_en_attente(self):
        return self.statut == 'en_attente'

    def est_en_cours(self):
        return self.statut == 'en_cours'

    def est_terminee(self):
        return self.statut == 'terminee'

    def terminer(self):
        # Utilisée dans fiche_traiter() pour marquer une fiche comme terminée
        if self.est_terminee():
            raise ValueError("Cette fiche est déjà marquée comme terminée.")
        self.statut = 'terminee'
        self.save()
    
    def mettre_en_cours(self):
        if self.est_terminee():
            raise ValueError("Une fiche terminée ne peut pas être rouverte.")
        self.statut = 'en_cours'
        self.save()


    class Meta:
        permissions = [
            ("can_create_ficheDecharge", "Peut créer une fiche de décharge"),
            ("can_view_ficheDecharge", "Peut consulter les fiches de décharge"),
            ("can_viewdetail_ficheDecharge", "Peut voir les details d'une fiche de décharge"),
            ("can_edit_ficheDecharge", "Peut modifier une fiche de décharge"),
            ("can_delete_ficheDecharge", "Peut supprimer une fiche de décharge"),
        ]


# ===========================================================================
# AFFECTATION
# ===========================================================================

class Affectation(models.Model):
    technicien = models.ForeignKey(Employe,on_delete=models.SET_NULL,null=True,limit_choices_to={'role': 'technicien'})
    fiche = models.ForeignKey(FicheDecharge,on_delete=models.CASCADE,related_name='fiches_affectes')
    date_affectation = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Affectation de {self.technicien} sur Fiche N°{self.fiche.numDecharge}"
    
    def assigner_technicien(self, technicien):
         # Utilisée dans assigner_technicien()  
        if self.fiche.est_terminee():
            raise ValueError("Impossible d'assigner un technicien à une fiche déjà terminée.")
        self.technicien = technicien
        self.fiche.statut = 'en_cours'
        self.save()


# ===========================================================================
# DIAGNOSTIC
# ===========================================================================

class Diagnostic(models.Model):
    affectation = models.ForeignKey(Affectation, on_delete=models.CASCADE)
    constatations = models.TextField()
    conclusion = models.TextField()
    solutions = models.TextField()
    heureDebut = models.DateTimeField()
    heureFin = models.DateTimeField()
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        fiche = self.affectation.fiche # on récupère la fiche via affectation
        if not fiche.est_terminee():
            fiche.terminer()
    def __str__(self):
            return f"Ce diagnostic a permit de constater que le réel problème de cet équipement était : - {self.conclusion} "

    class Meta:
        permissions = [
            ("can_create_diagnostic", "Peut créer un diagnostic"),
            ("can_view_diagnostic", "Peut consulter les diagnostics"),
            ("can_edit_diagnostic", "Peut modifier un diagnostic"),
        ]

# ===========================================================================
# PIECE
# ===========================================================================
class Piece(models.Model):
    designation= models.CharField(max_length=100) 
    def __str__(self):
        return self.designation 


# ===========================================================================
# DEVI
# ===========================================================================
class Devi(models.Model):
    diagnostic = models.ForeignKey(Diagnostic,on_delete=models.CASCADE, related_name="diangnostic_lie")
    reference = models.CharField(max_length=20, unique=True)             
    mainOeuvre = models.IntegerField(default=0)                          
    date_creation = models.DateTimeField(auto_now_add=True)              
    is_approuvate = models.BooleanField(default=False)  
    is_paid = models.BooleanField(default=False)                 

    def __str__(self):
        return f"Devis {self.reference}"  

    def calculer_prix_total(self):
        total_lignes = sum(ligne.calculer_prix_ht() for ligne in self.lignes_devis.all())
        return total_lignes + self.mainOeuvre

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        
# ===========================================================================
# LIGNEDEVI
# ===========================================================================
class LigneDevi(models.Model):
    devis = models.ForeignKey(Devi, on_delete=models.CASCADE, related_name="lignes_devis") 
    piece= models.ForeignKey(Piece, on_delete=models.SET_NULL, null=True, related_name="lignes") 
    prixUnit = MoneyField(max_digits=10, decimal_places=2, default_currency='XAF')   
    quantite = models.IntegerField()                                                

    def calculer_prix_ht(self):
        return int(self.prixUnit.amount) * self.quantite

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.piece.designation} ({self.quantite} x {self.prixUnit})"

    class Meta:
        permissions = [
            ("can_create_quote", "Peut élaborer un devis"),
            ("can_approve_quote", "Peut approuver un devis"),
            ("can_view_quote", "Peut consulter les devis"),
            ("can_edit_quote", "Peut modifier un devis"),
            ("can_delete_quote", "Peut supprimer un devis"),
        ]


# ===========================================================================
# REPARATION
# ===========================================================================
class Reparation(models.Model):
    # OneToOneField → un devis approuvé donne lieu à une seule intervention
    devis = models.OneToOneField('Devi', on_delete=models.CASCADE)
    description = models.TextField(blank=True, null=True)
    date_debut = models.DateTimeField()
    date_fin = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = "Reparation"
        verbose_name_plural = "Reparations"
        
# ===========================================================================
# PAIEMENT
# ===========================================================================
class Paiement(models.Model):
    somme = MoneyField(max_digits=10, decimal_places=2,default_currency='XAF')
    comptable = models.ForeignKey(Employe,on_delete=models.CASCADE,limit_choices_to={'role': 'comptable'},default=1)
    fiche = models.ForeignKey(FicheDecharge,on_delete=models.CASCADE,related_name='paiements')
    MOTIF_CHOICES = [
        ('Diagnostic', 'Diagnostic'),
        ('Devis', 'Devis'),
    ]
    motif = models.CharField(max_length=20, choices=MOTIF_CHOICES, blank=False, default='Diagnostic')
    datePaiement = models.DateTimeField(auto_now_add=True)
    paid = models.BooleanField(default=False) 
    def valider_paiement(self):
        self.paid = True
        self.save()
        if self.motif == 'Devis':
            try:
                affectation = self.fiche.fiches_affectes.last()
                diagnostic  = Diagnostic.objects.filter(
                    affectation=affectation             # on cherche le diagnostic lié à cette affectation
                ).last()
                devi = Devi.objects.filter(
                    diagnostic=diagnostic             # on cherche le diagnostic lié à ce devis
                ).last()
                if devi:
                    devi.is_paid = True
                    devi.save()
            except Exception as e:
                print(f"Erreur : {e}")
        return self
    def __str__(self):
            return f"Paiement {self.motif} - {self.somme}"
    def est_diagnostic(self):
        return self.motif == 'Diagnostic'
    def est_devis(self):
        # Retourne True si le motif du paiement est un Devis 
        return self.motif == 'Devis'

    class Meta:
        permissions = [
            ("can_make_payment", "Peut effectuer un paiement"),
            ("can_validate_payment", "Peut encaisser un paiement"),
        ]

# ===========================================================================
# FICHE DE RESTITUTION
# ===========================================================================

class FicheRestitution(models.Model):
    numRestitution = models.AutoField(primary_key=True, unique=True)
    receptionniste = models.ForeignKey(
        Employe,
        on_delete=models.CASCADE,
        limit_choices_to={'role': 'receptionniste'},
        default=1
    )
    fiche= models.ForeignKey(FicheDecharge, on_delete=models.CASCADE)
    etat = models.TextField()
    dateRestitution = models.DateTimeField(auto_now_add=True)

    def __str__(self):
            return f"Fiche restitution N°{self.numRestitution} remit - {self.etat}"


    def calculer_duree(self):
        try:
            return (self.dateRestitution - self.fiche.dateJour).days
        except:
            return None
