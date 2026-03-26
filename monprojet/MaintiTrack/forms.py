from django import forms
from django.utils import timezone
from django.contrib.auth.models import User
from django.forms import BaseInlineFormSet, inlineformset_factory
from django.core.exceptions import ValidationError
from .models import Employe, Client, Equipement, Ordinateur, Imprimante,Panne, FicheDecharge, Paiement, Diagnostic, Devi, Piece,LigneDevi, Affectation, Reparation,FicheRestitution
from phonenumber_field.formfields import PhoneNumberField


# ===========================================================================
# FORMULAIRE D'INSCRIPTION
# ===========================================================================

class RegistrationForm(forms.ModelForm):
    username = forms.CharField(
        label="Nom d'utilisateur",
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Nom d'utilisateur"
        })
    )
    email = forms.EmailField(
        label="Email",
        max_length=100,
        required=True,
        widget=forms.EmailInput(attrs={
            "class": "form-control",
            "placeholder": "Adresse email"
        })
    )
    password = forms.CharField(
        label="Mot de passe",
        max_length=100,
        required=True,
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "Mot de passe"
        })
    )
    confirm_password = forms.CharField(
        label="Confirmer le mot de passe",
        max_length=100,
        required=True,
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "Confirmer le mot de passe"
        })
    )

    class Meta:
        model = User
        fields = ('email', 'username', 'password')

    def clean(self):
        # clean() est appelé après la validation de chaque champ individuel
        # on l'utilise ici pour comparer les deux mots de passe saisis
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password and confirm_password and password != confirm_password:
            raise ValidationError("Les mots de passe ne correspondent pas.")

        return cleaned_data


# ===========================================================================
# FORMULAIRE CLIENT
# ===========================================================================

class ClientForm(forms.ModelForm):
    name = forms.CharField(
        label="Nom",
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Nom du client"
        })
    )
    prenom = forms.CharField(
        label="Prénom",
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Prénom du client"
        })
    )
    telephone = PhoneNumberField(
        region='CM',
        label="Numéro de téléphone",
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Ex: +237 6XX XXX XXX"
        })
    )
    quartier = forms.CharField(
        label="Quartier",
        max_length=50,
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Quartier de résidence"
        })
    )

    class Meta:
        model = Client
        fields = ['name', 'prenom', 'telephone', 'quartier']


# ===========================================================================
# FORMULAIRE EQUIPEMENT
# ===========================================================================

class EquipementForm(forms.ModelForm):
    numSerie = forms.CharField(
        label="Numéro de série",
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Numéro de série de l'appareil"
        })
    )
    typeEquipement = forms.ChoiceField(
        choices=Equipement.TYPE_CHOICES,
        label="Type d'équipement",
        required=True,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    client = forms.ModelChoiceField(
        queryset=Client.objects.all(),
        label="Client propriétaire",
        required=True,
        empty_label="Sélectionner un client",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    marque = forms.CharField(
        label="Marque",
        max_length=50,
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Marque de l'équipement"
        })
    )

    class Meta:
        model = Equipement
        fields = ['numSerie', 'typeEquipement', 'client', 'marque']

    def clean(self):
        # Vérification de doublon au niveau du formulaire, en complément du clean() du modèle
        # Cela permet d'afficher un message d'erreur précis avant même d'appeler save()
        cleaned_data = super().clean()
        client = cleaned_data.get('client')
        marque = cleaned_data.get('marque')
        type_equipement = cleaned_data.get('typeEquipement')
        numSerie = cleaned_data.get('numSerie')

        if client and marque and type_equipement and numSerie:
            equipement_existant = Equipement.objects.filter(
                client=client,
                marque=marque,
                numSerie=numSerie,
                typeEquipement=type_equipement
            )
            # En mode modification, on exclut l'objet en cours pour ne pas se comparer à soi-même
            if self.instance.pk:
                equipement_existant = equipement_existant.exclude(pk=self.instance.pk)

            if equipement_existant.exists():
                eq = equipement_existant.first()
                raise ValidationError(
                    f"⚠️ Un équipement {marque} ({type_equipement}) existe déjà "
                    f"pour {client.get_nom_complet()} (N°{eq.numSerie})."
                )
        return cleaned_data


# ===========================================================================
# FORMULAIRE ORDINATEUR
# ===========================================================================

class OrdinateurForm(forms.ModelForm):
    # Ce formulaire est utilisé en combinaison avec EquipementForm dans EquipementCreateView
    cpu = forms.CharField(
        label="Processeur (CPU)",
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Ex: Intel Core i5 2.4GHz"
        })
    )
    se = forms.CharField(
        label="Système d'exploitation",
        max_length=50,
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Ex: Windows 11, Ubuntu 22.04"
        })
    )
    ram = forms.IntegerField(
        label="Mémoire RAM (Go)",
        required=True,
        min_value=1,
        widget=forms.NumberInput(attrs={
            "class": "form-control",
            "placeholder": "Ex: 8"
        })
    )
    disque = forms.ChoiceField(
        choices=Ordinateur.DISK_CHOICES,
        label="Type de disque",
        required=True,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model = Ordinateur
        fields = ['cpu', 'se', 'ram', 'disque']


# ===========================================================================
# FORMULAIRE IMPRIMANTE
# ===========================================================================

class ImprimanteForm(forms.ModelForm):
    # Ce formulaire est utilisé en combinaison avec EquipementForm dans EquipementCreateView
    connectivite = forms.CharField(
        label="Connectivité",
        max_length=50,
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Ex: USB, WiFi, Ethernet"
        })
    )
    technologie = forms.ChoiceField(
        choices=Imprimante.TECHNOLOGY_CHOICES,
        label="Technologie",
        required=True,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model = Imprimante
        fields = ['connectivite', 'technologie']
        
# ===========================================================================
# FORMULAIRE PANNE
# ===========================================================================
class PanneForm(forms.ModelForm):
    libelle = forms.CharField(     
        label="Problème de la pièce",
        required=True,
        widget=forms.TextInput(attrs={
            'class':       'form-control',
            'placeholder': 'ex: Disque dur defectueux'
        })
    )

    class Meta:
        model  = Panne
        fields = ['libelle']



# ===========================================================================
# FORMULAIRE FICHE DE DECHARGE
# ===========================================================================

class FicheDechargeForm(forms.ModelForm):
    equipement = forms.ModelChoiceField(
        queryset=Equipement.objects.all(),
        required=True,
        empty_label="Sélectionner un équipement",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    technicien = forms.ModelChoiceField(
        queryset=Employe.objects.filter(role='technicien'),
        label="Technicien assigné",
        required=False,
        empty_label="Aucun technicien assigné pour l'instant",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    panne = forms.ModelChoiceField(
        queryset=Panne.objects.all(),
        label="Panne",
        required=True,
        empty_label="Par exemple ecran bleue",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    description = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': "Description du problème signalé par le client..."
        })
    )
    dateRdv = forms.DateTimeField(
        required=True,
        input_formats=['%Y-%m-%dT%H:%M'],  # format attendu par l'input datetime-local HTML
        widget=forms.DateTimeInput(attrs={
            'type': 'datetime-local',
            'class': 'form-control'
        }, format='%Y-%m-%dT%H:%M')
    )

    class Meta:
        model = FicheDecharge
        fields = ['equipement', 'panne','description', 'dateRdv', 'technicien']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # En mode modification, on pré-remplit le champ dateRdv avec la valeur existante
        # au bon format pour que le widget datetime-local puisse l'afficher correctement
        if self.instance and self.instance.dateRdv:
            self.initial['dateRdv'] = self.instance.dateRdv.strftime('%Y-%m-%dT%H:%M')

    def clean_dateRdv(self):
        # Validation : la date de rendez-vous doit être dans le futur
        date_rdv = self.cleaned_data['dateRdv']
        if date_rdv <= timezone.now():
            raise forms.ValidationError(
                "La date du rendez-vous doit être postérieure à la date actuelle."
            )
        return date_rdv

# ===========================================================================
# FORMULAIRE D'AFFECTATION
# ===========================================================================

class AffectationForm(forms.ModelForm):
    technicien = forms.ModelChoiceField(
        queryset=Employe.objects.filter(role='technicien'),
        label="Technicien assigné",
        required=True,
        empty_label="Affecter une fiche à un technicien",
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model  = Affectation
        fields = ['technicien'] 


# ===========================================================================
# FORMULAIRE PAIEMENT
# ===========================================================================

class PaiementForm(forms.ModelForm):
    motif = forms.ChoiceField(
        choices=Paiement.MOTIF_CHOICES,
        label="Motif du paiement",
        required=True,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    somme = forms.DecimalField(
        label="Montant (XAF)",
        required=True,
        min_value=1,
        widget=forms.NumberInput(attrs={
            "class": "form-control",
            "placeholder": "Montant en XAF"
        })
    )
    fiche = forms.ModelChoiceField(
        queryset=FicheDecharge.objects.all(),
        label="Fiche de décharge",
        required=True,
        empty_label="Sélectionner une fiche",
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model = Paiement
        fields = ['somme', 'motif', 'fiche','paid']


# ===========================================================================
# FORMULAIRE DIAGNOSTIC
# ===========================================================================
class DiagnosticForm(forms.ModelForm):
    constatations = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
        })
    )
    conclusion = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
        })
    )
    solutions= forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
        })
    )
    heureDebut = forms.DateTimeField(
        required=True,
        input_formats=['%Y-%m-%dT%H:%M'], 
        widget=forms.DateTimeInput(attrs={
            'type': 'datetime-local',
            'class': 'form-control'
        }, format='%Y-%m-%dT%H:%M')
    )
    heureFin= forms.DateTimeField(
        required=True,
        input_formats=['%Y-%m-%dT%H:%M'],  
        widget=forms.DateTimeInput(attrs={
            'type': 'datetime-local',
            'class': 'form-control'
        }, format='%Y-%m-%dT%H:%M')
    )

    class Meta:
        model = Diagnostic
        fields = ['constatations', 'conclusion', 'solutions', 'heureDebut', 'heureFin']

        
# ===========================================================================
# FORMULAIRE DEVI
# ===========================================================================
class DeviForm(forms.ModelForm):
    diagnostic = forms.ModelChoiceField(      
        queryset=Diagnostic.objects.all(),
        label="Diagnostic lié",
        required=True,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    # Filtrer les diagnostics selon le technicien connecté
    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user:
            self.fields["diagnostic"].queryset = Diagnostic.objects.filter(
                affectation__technicien__user=user
            )
    reference = forms.CharField(
        label="Référence",
        required=True,
        widget=forms.TextInput(attrs={
            'class':'form-control'})
    )
    mainOeuvre = forms.IntegerField(    
        label="Main d'œuvre (XAF)",
        required=True,
        min_value=0,
        widget=forms.NumberInput(attrs={
            'class':'form-control'})
    )

    class Meta:
        model  = Devi
        fields = ['diagnostic', 'reference', 'mainOeuvre']


# ===========================================================================
# FORMULAIRE PIECE
# ===========================================================================
class PieceForm(forms.ModelForm):
    designation = forms.CharField(     
        label="Désignation de la pièce",
        required=True,
        widget=forms.TextInput(attrs={
            'class':       'form-control',
            'placeholder': 'ex: Disque dur SSD 500Go'
        })
    )

    class Meta:
        model  = Piece
        fields = ['designation']


# ===========================================================================
# FORMULAIRE LIGNEDEVI
# ===========================================================================
class LigneDeviForm(forms.ModelForm):
    piece = forms.ModelChoiceField(
        queryset=Piece.objects.all(),    
        label="Pièce",
        required=True,
        empty_label="Sélectionner une pièce",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    quantite = forms.IntegerField(
        label="Quantité",
        required=True,
        min_value=1,
        widget=forms.NumberInput(attrs={
            'class':       'form-control',
            'placeholder': 'Quantité'
        })
    )
    prixUnit = forms.DecimalField(  label="Prix unitaire (XAF)",
        required=True,
        min_value=0,
        widget=forms.NumberInput(attrs={
            'class':       'form-control',
            'placeholder': 'Prix unitaire'
        })
    )

    class Meta:
        model  = LigneDevi
        fields = ['piece', 'quantite', 'prixUnit']
        

class BaseLigneDeviFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        for form in self.forms:
            # Si le formulaire est vide, on l'ignore
            if not form.cleaned_data:
                continue
            # Si la ligne est supprimée, on l'ignore
            if form.cleaned_data.get("DELETE"):
                continue
            piece = form.cleaned_data.get("piece")
            quantite = form.cleaned_data.get("quantite")
            prix = form.cleaned_data.get("prixUnit")
            # Si toute la ligne est vide → on ignore
            if not piece and not quantite and not prix:
                form.cleaned_data["DELETE"] = True
        
LigneDeviFormSet = inlineformset_factory(
    Devi, LigneDevi,
    form = LigneDeviForm,
    formset=BaseLigneDeviFormSet, # Utilise les régles personnalisées écrites dans BaseLigneDeviFormSet 
    fields=("piece", "prixUnit", "quantite"), 
    extra=5,  
    max_num=30,                                      
    can_delete=True  
)
       