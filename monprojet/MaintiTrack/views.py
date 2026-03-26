

from django.shortcuts import render, redirect, get_object_or_404
# get_object_or_404 cherche un objet en base, retourne une page 404 si introuvable
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.views.generic import CreateView, ListView, UpdateView, DeleteView, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
# LoginRequiredMixin  version mixin de login_required pour les vues génériques 
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db import transaction
# transaction.atomic()  garantit que toutes les opérations DB réussissent ensemble ou échouent ensemble
import io
from django.utils import timezone
from .forms import LigneDeviFormSet
from django.http import FileResponse
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from MaintiTrack.forms import (
    RegistrationForm, ClientForm, EquipementForm,
    OrdinateurForm, ImprimanteForm, FicheDechargeForm,PieceForm, PaiementForm,DiagnosticForm, DeviForm, LigneDeviForm, AffectationForm,PanneForm
)
from .models import Employe, Client, Equipement, Ordinateur, Imprimante, FicheDecharge, Paiement, Diagnostic, Devi, LigneDevi, Affectation,Piece,Panne,Reparation,  FicheRestitution

#API
from rest_framework import generics
from rest_framework.views import APIView
from .serializers import ReparationSerializer,FicheRestitutionSerializer
from .permissions import EstComptable, EstDirecteur, EstReceptionniste,EstTechnicien 
from rest_framework.exceptions import ValidationError
# ============================================================
# AUTHENTIFICATION
# ============================================================

def register_view(request):
    if request.method == 'POST':
        user_form = RegistrationForm(request.POST)
        if user_form.is_valid():
            new_user = user_form.save(commit=False)
            new_user.set_password(user_form.cleaned_data['password'])
            new_user.save()
            return redirect("login")
    else:
        user_form = RegistrationForm()
    return render(request, 'registration/register.html', {'user_form': user_form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect_user_dashboard(request.user)
    if request.method == 'POST':
        # Récupération des champs du formulaire de connexion
        username = request.POST['username']
        password = request.POST['password']

        if username and password:
            # On vérifie si les identifiants sont corrects
            user = authenticate(request, username=username, password=password)

            if user is not None:
                login(request, user)
                return redirect_user_dashboard(user)
            else:
                return render(request, 'registration/login.html', {
                    'error': "Nom d'utilisateur ou mot de passe incorrect"
                })
        else:
            return render(request, 'registration/login.html', {
                'error': 'Veuillez remplir tous les champs'
            })
    return render(request, 'registration/login.html')


def logout_view(request):
    logout(request)
    return redirect('home')

def redirect_user_dashboard(user):
    if user.is_superuser:
        return redirect('admin_dashboard')
    try:
        employe = Employe.objects.get(user=user)
    except Employe.DoesNotExist:
        return redirect('home')
    if employe.est_technicien():
        return redirect('espace_technicien', matricule=employe.matricule)
    elif employe.est_comptable():
        return redirect('espace_comptable', matricule=employe.matricule)
    elif employe.est_receptionniste():
        return redirect('espace_receptionniste', matricule=employe.matricule)
    else:
        return redirect('home')


# ============================================================
# DIRECTEUR / ADMIN
# ============================================================
@login_required
def admin_dashboard(request):
    fiches = FicheDecharge.objects.filter(paiements__motif='Diagnostic',paiements__paid=True).exclude(statut='terminee').distinct().order_by('-dateJour')
    devis = Devi.objects.all().order_by('-date_creation')
    context = {
        'fiches': fiches,
        'devis' : devis,
    }
    return render(request, 'profile/directeur.html', context)

# ============================================================
# Affectation
# ============================================================
def affecter_technicien(request, pk):
    fiche = get_object_or_404(FicheDecharge, pk=pk)
    if request.method == 'POST':
        form = AffectationForm(request.POST)
        if form.is_valid():
            technicien = form.cleaned_data['technicien'] 
            try:
                if fiche.est_terminee():
                    raise ValueError("Impossible d'assigner un technicien à une fiche terminée.")
                Affectation.objects.create(technicien=technicien, fiche=fiche)
                if fiche.est_en_attente():
                    fiche.mettre_en_cours()
                messages.success(request, f"✅ {technicien.get_nom_complet()} assigné avec succès.")
            except ValueError as e:
                messages.error(request, str(e))
            return redirect('admin_dashboard')
    else:
        form = AffectationForm()  # formulaire vide au GET

    return render(request, 'affectation/affectation_technicien.html', {'fiche': fiche,'form': form,})


class AffectationUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = Affectation  
    fields  = ['technicien']  
    template_name = 'affectation/affectation_update.html'
    success_url   = reverse_lazy('admin_dashboard')
    permission_required = "MaintiTrack.change_affectation"                                       
    def form_valid(self, form):
        affectation = form.save(commit=False)
        if affectation.fiche.est_terminee():
            messages.error(self.request, "❌ Cette fiche est terminée, impossible de modifier.")
            return self.form_invalid(form)
        affectation.save() 
        messages.success(self.request, "✅ Affectation modifiée avec succès.")
        return super().form_valid(form)


# ============================================================
# APPROUVER DEVIS
# ============================================================
@login_required
def approuver_devis(request, pk):
    devi = get_object_or_404(Devi, pk=pk)
    if devi.is_approuvate:
        # déjà approuvé message info
        messages.info(request, f"Le devis {devi.reference} est déjà approuvé.")
        return redirect('admin_dashboard')
    devi.is_approuvate = True
    devi.save()
    messages.success(request, f"✅ Devis {devi.reference} approuvé avec succès.")
    return redirect('admin_dashboard')


# ============================================================
# TECHNICIEN
# ============================================================
@login_required
def espace_technicien(request, matricule):
    employe = get_object_or_404(Employe, matricule=matricule, role='technicien')
    if request.user != employe.user:
        messages.error(request, "❌ Vous n'avez pas accès à cet espace.")
        return redirect('home')
    # On récupère toutes les fiches assignées à ce technicien
    fiches_assignees = FicheDecharge.objects.filter(
        fiches_affectes__technicien=employe
    ).select_related(
        'equipement',           
        'equipement__client'   
    ).order_by('-dateJour')   
    context = {
        'employe': employe,
        'fiches': fiches_assignees,
        'total_fiches': fiches_assignees.count(),
        'fiches_en_cours': fiches_assignees.filter(statut='en_cours').count(),
        'fiches_terminees': fiches_assignees.filter(statut='terminee').count(),
    }
    return render(request, 'profile/espace_technicien.html', context)


@login_required
def fiche_traiter(request, pk):
    fiche = get_object_or_404(FicheDecharge, numDecharge=pk)
    if request.method == 'POST':
        form = DiagnosticForm(request.POST)
       
        if form.is_valid():
            diagnostic = form.save(commit=False)
            affectation = fiche.fiches_affectes.last()
            diagnostic.affectation = affectation
            diagnostic.save()
            messages.success(request, f"✅ Diagnostic enregistré. Fiche N°{fiche.numDecharge} terminée.")
            return redirect('devi_add')
    else:
        form = DiagnosticForm()

    return render(request, 'diagnostic/diagnostic_add.html', {
        'form': form,    # formulaire diagnostic
        'fiche': fiche,  # fiche concernée 
    })

# ============================================================
# DIAGNOSTIC
# ============================================================
class DiagnosticCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Diagnostic                                          
    form_class = DiagnosticForm                                  
    success_url = reverse_lazy('devis_add')               
    template_name = 'diagnostic/diagnostic_add.html'              
    permission_required = "MaintiTrack.can_create_diagnostic"                                       

    def form_valid(self, form):
        diagnostic = form.save(commit=False) 
        affectation = Affectation.objects.filter(
            fiche__statut='en_cours'
        ).last()
        if affectation is None:
            messages.error(self.request, "❌ Aucune affectation disponible.")
            return self.form_invalid(form)
        diagnostic.affectation = affectation
        diagnostic.save()
        messages.success(self.request, "✅ Diagnostic enregistré.")
        return redirect(self.success_url)
    def form_invalid(self, form):
        print(form.errors)
        return super().form_invalid(form)

class DiagnosticUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = Diagnostic
    form_class = DiagnosticForm
    template_name = 'diagnostic/diagnostic_update.html'
    permission_required = "MaintiTrack.change_diagnostic"
    
    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return Diagnostic.objects.all.order_by('-affectation')
        employe = user.employe_profile
        return Diagnostic.objects.filter(
            affectation__technicien=employe
        ).order_by('-affectation')
    def form_valid(self, form):
        self.object = form.save()
        messages.success(self.request, "✅ diagnostic modifié avec succès")
        return super().form_valid(form)
    def get_success_url(self):
        return reverse('diagnostic_detail', kwargs={'pk': self.object.pk})

class DiagnosticDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    model = Diagnostic
    template_name = 'diagnostic/diagnostic_detail.html'
    context_object_name = 'diagnostics' 
    permission_required = "MaintiTrack.view_diagnostic"
    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return Diagnostic.objects.all.order_by('-affectation')
        employe = user.employe_profile
        return Diagnostic.objects.filter(
            affectation__technicien=employe
        ).order_by('-affectation')
    
class DiagnosticListView(ListView):
    model = Diagnostic
    template_name = 'diagnostic/diagnostic_list.html'
    context_object_name = 'diagnostics'                         
    queryset = Diagnostic.objects.all()      
    paginate_by = 15 
    permission_required = "MaintiTrack.can_view_diagnostic"
    
    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return Diagnostic.objects.all.order_by('-affectation')
        employe = user.employe_profile
        return Diagnostic.objects.filter(
            affectation__technicien=employe
        ).order_by('-affectation')

class DiagnosticDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = Diagnostic
    template_name = 'diagnostic/diagnostic_delete.html'
    context_object_name = 'diagnostics'
    permission_required = "MaintiTrack.delete_diagnostic"

    def delete(self, request, *args, **kwargs):
        self.object = self.get_object() 
        messages.success(request, f"✅ diagnostic  supprimé avec succès")
        return super().delete(request, *args, **kwargs)

    def get_success_url(self):
        return reverse_lazy('diagnostic_list')
    


# ============================================================
#PIECE
# ============================================================
class PieceCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Piece                                         
    form_class = PieceForm  
    success_url = reverse_lazy('piece_list')               
    template_name = 'piece/piece_add.html'              
    permission_required = "MaintiTrack.add_piece"  

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"✅ Pièce enregistrée avec succès.")
        return response

    def form_invalid(self, form):
        print(form.errors)
        return super().form_invalid(form)

class PieceListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = Piece
    template_name = 'piece/piece_list.html'
    context_object_name = 'pieces'
    permission_required = "MaintiTrack.view_piece"
    paginate_by = 15
    queryset=Piece.objects.all() 

class PieceUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = Piece
    form_class = PieceForm
    context_object_name = 'pieces'
    template_name = 'piece/piece_update.html'
    permission_required = "MaintiTrack.change_piece"
    success_url = reverse_lazy('piece_list')

    def form_valid(self, form):
        messages.success(self.request, "✅ Pièce modifiée avec succès.")
        return super().form_valid(form)
    
    def form_invalid(self, form):
        messages.error(self.request, "❌ Veuillez corriger les erreurs ci-dessous.")
        return super().form_invalid(form)

class PieceDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = Piece
    template_name = 'piece/piece_delete.html'
    permission_required = "MaintiTrack.delete_piece"
    success_url = reverse_lazy('piece_list')
    context_object_name = 'pieces'

    def delete(self, request, *args, **kwargs): 
        messages.success(request, f"✅ Piece supprimée avec succès.")
        return super().delete(request, *args, **kwargs)


# ============================================================
# Devi
# ============================================================
class DeviCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model               = Devi
    form_class          = DeviForm
    template_name       = "devi/devi_add.html"
    success_url         = reverse_lazy("devi_list")
    permission_required = "MaintiTrack.add_devi"
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs
    def get_context_data(self, **kwargs):
        data = super().get_context_data(**kwargs)
        if self.request.POST:
            data["lignes"] = LigneDeviFormSet(self.request.POST) # formset rechargé avec les données soumises
        else:
            data["lignes"] = LigneDeviFormSet()  # formset vide → 5 lignes vides (extra=5)
        return data                                

    def form_valid(self, form):
        context = self.get_context_data()
        lignes = context["lignes"]
        with transaction.atomic():
            self.object = form.save() # self.object c'est le Devi sauvegardé avec son pk
            if lignes.is_valid():
                lignes.instance = self.object
                lignes.save()
            else:
                messages.error(self.request, "❌ Erreur dans les lignes du devis.")
                return self.form_invalid(form)
        messages.success(self.request, f"✅ Devis {self.object.reference} créé.")
        return redirect(self.success_url)
    def form_invalid(self, form):
        messages.error(self.request, "❌ Veuillez corriger les erreurs.")
        return super().form_invalid(form)


class DeviUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = Devi
    form_class = DeviForm
    template_name = "devi/devi_update.html"
    success_url = reverse_lazy("devi_list")
    permission_required = "MaintiTrack.change_devi"

    # Cette fonction permet d'envoyer des données supplémentaires au template
    def get_context_data(self, **kwargs):
        # On récupère le contexte de base de Django (formulaire principal)
        data = super().get_context_data(**kwargs)
        if self.request.POST:
            # instance=self.object permet de lier les lignes au devis actuel
            data["lignes"] = LigneDeviFormSet(self.request.POST, instance=self.object)
        else:
            data["lignes"] = LigneDeviFormSet(instance=self.object)
        return data

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return Devi.objects.all().order_by('-date_creation')
        employe = user.employe_profile
        return Devi.objects.filter(diagnostic__affectation__technicien=employe).order_by('-date_creation')

    def form_valid(self, form):
        context = self.get_context_data()  # On récupère le contexte et les lignes du devis
        lignes = context["lignes"]    # On récupère le formset des lignes du devis
        with transaction.atomic():  # si une erreur arrive, rien n'est enregistré
            # On sauvegarde les modifications du devis principal
            self.object = form.save()
            if lignes.is_valid(): # Vérifie si les lignes du devis sont valides
                lignes.instance = self.object # On lie les lignes au devis en cours de modification
                lignes.save()
            else:
                messages.error(self.request, "❌ Erreur dans les lignes.")
                return self.form_invalid(form)
        messages.success(self.request, f"✅ Devis {self.object.reference} modifié.")
        return redirect(self.success_url)
    def form_invalid(self, form):
        messages.error(self.request, "❌ Veuillez corriger les erreurs.")
        return super().form_invalid(form)


class DeviListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = Devi
    template_name = "devi/devi_list.html"
    context_object_name = "devis" 
    permission_required = "MaintiTrack.view_devi"  
    queryset = Devi.objects.all().order_by('-date_creation')
    paginate_by = 10
    
    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return Devi.objects.all().order_by('-date_creation')
        employe = user.employe_profile
        return Devi.objects.filter(
            diagnostic__affectation__technicien=employe
        ).order_by('-date_creation')
        
class DeviDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    model = Devi
    form_class = DeviForm
    template_name = "devi/devi_detail.html"
    context_object_name = "devis"
    permission_required = "MaintiTrack.view_devi"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # toutes les lignes du devis
        context['lignes'] = self.object.lignes_devis.all()
        # prix total calculé
        context['prix_total'] = self.object.calculer_prix_total()
        return context 
    
    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return Devi.objects.all().order_by('-date_creation')
        employe = user.employe_profile
        return Devi.objects.filter(
            diagnostic__affectation__technicien=employe
        ).order_by('-date_creation')

class DeviDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = Devi
    form_class = DeviForm
    template_name = "devi/devi_delete.html"
    success_url = reverse_lazy("devi_list")
    permission_required = "MaintiTrack.delete_devi"
    
    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        messages.success(request, f"✅ Devis {self.object.reference} supprimé.")



# ============================================================
# COMPTABLE
# ============================================================
@login_required
def espace_comptable(request, matricule):
    employe = get_object_or_404(Employe, matricule=matricule, role='comptable')
    return render(request, "profile/espace_comptable.html", {"employe": employe})

   
#============================================================
# PAIEMENT
# ============================================================

class PaiementCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Paiement
    form_class = PaiementForm
    template_name = 'paiement/paiement_add.html'
    permission_required = "MaintiTrack.add_paiement"
    success_url = reverse_lazy('paiement_list')
    def form_valid(self, form):
        paiement = form.save(commit=False)
        paiement.comptable = self.request.user.employe_profile
        paiement.save()
        paiement.valider_paiement()
        messages.success(self.request, "✅ Paiement encaissé avec succès.")
        return redirect(self.success_url)

class PaiementListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = Paiement
    template_name = 'paiement/paiement_list.html'
    context_object_name = 'paiements'
    permission_required = "MaintiTrack.view_paiement"
    paginate_by = 20

    def get_queryset(self):
        return super().get_queryset().order_by('-datePaiement')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Séparer les paiements diagnostic des paiements devis
        context['paiements_diagnostic'] = Paiement.objects.filter(motif='Diagnostic')
        context['paiements_devis'] = Paiement.objects.filter(motif='Devis')
        return context

class PaiementUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = Paiement
    form_class = PaiementForm
    template_name = 'paiement/paiement_update.html'
    permission_required = "MaintiTrack.change_paiement"

    def form_valid(self, form):
        self.object = form.save()
        messages.success(self.request, "✅ Paiement edité avec succès")
        return super().form_valid(form)

    def get_success_url(self):
        # Après modification, on redirige vers la page de détail de ce client
        return reverse('paiement_detail', kwargs={'pk': self.object.pk})


class PaiementDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    model = Paiement
    template_name = 'paiement/paiement_detail.html'
    context_object_name = 'paiements' 
    permission_required = "MaintiTrack.view_paiement"                                      


class PaiementDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = Paiement
    template_name = 'paiement/paiement_delete.html'
    context_object_name = 'paiements'
    permission_required = "MaintiTrack.delete_paiement"

    def delete(self, request, *args, **kwargs):
        self.object = self.get_object() 
        messages.success(request, f"✅ Paiement {self.id} supprimé avec succès")
        return super().delete(request, *args, **kwargs)

    def get_success_url(self):
        return reverse_lazy('paiement_list')  # retour à la liste après suppression


# ============================================================
# RECEPTIONNISTE
# ============================================================
@login_required  # Empêche l'accès si l'utilisateur n'est pas connecté
def espace_receptionniste(request, matricule):
    employe = get_object_or_404(Employe, matricule=matricule, role='receptionniste'
    )
    aujourd_hui = timezone.now().date()
    equipements_aujourdhui = Equipement.objects.filter(
        receptionniste=employe,           # équipements enregistrés par cet employé
        register_at__date=aujourd_hui     # équipements ajoutés aujourd'hui
    ).order_by('-register_at')          
    # Données envoyées vers le fichier HTML
    context = {
        "employe": employe,
        "equipements_aujourdhui": equipements_aujourdhui,
        "receptionniste":True
    }
    return render(request, "profile/espace_receptionniste.html", context)

# ============================================================
# CLIENTS
# ============================================================

class ClientCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Client                                           # modèle concerné
    form_class = ClientForm                                  # formulaire à utiliser
    success_url = reverse_lazy('equipement_add')                # redirection après succès
    template_name = 'client/client_add.html'                 # template HTML à afficher
    permission_required = "MaintiTrack.can_register_client"  # permission nécessaire

    def form_valid(self, form):
        form.instance.receptionniste = self.request.user.employe_profile
        name = form.cleaned_data.get('name')
        telephone = form.cleaned_data.get('telephone')
        client_existant = Client.objects.filter(name=name, telephone=telephone).first()
        if client_existant:
            messages.error(self.request, f"⚠️ Ce client existe déjà : {name} ({telephone})")
            return redirect('equipement_add')
        self.object = form.save()
        messages.success(self.request, "✅ Client enregistré avec succès")
        return super().form_valid(form)  

    def form_invalid(self, form):
        print(form.errors)
        return super().form_invalid(form)


class ClientUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = Client
    form_class = ClientForm
    template_name = 'client/client_update.html'
    permission_required = "MaintiTrack.change_client"

    def form_valid(self, form):
        self.object = form.save()
        messages.success(self.request, "✅ Client modifié avec succès")
        return super().form_valid(form)

    def get_success_url(self):
        # Après modification, on redirige vers la page de détail de ce client
        return reverse('client_detail', kwargs={'pk': self.object.pk})


class ClientDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    model = Client
    template_name = 'client/client_detail.html'
    context_object_name = 'clients' 
    permission_required = "MaintiTrack.can_view_client"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['nombre_equipements'] = self.object.get_nombre_equipements()
        return context


class ClientListView(ListView):
    model = Client
    template_name = 'client/client_list.html'
    context_object_name = 'clients'                         
    queryset = Client.objects.all().order_by('name')        
    paginate_by = 15                                        


class ClientDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = Client
    template_name = 'client/client_delete.html'
    context_object_name = 'clients'
    permission_required = "MaintiTrack.delete_client"

    def delete(self, request, *args, **kwargs):
        self.object = self.get_object() 
        messages.success(request, f"✅ Client {self.object.get_nom_complet()} supprimé avec succès")
        return super().delete(request, *args, **kwargs)

    def get_success_url(self):
        return reverse_lazy('client_list')  # retour à la liste après suppression


# ============================================================
# EQUIPEMENTS
# ============================================================

class EquipementCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    # Vue pour enregistrer un équipement (ordinateur ou imprimante)
    model = Equipement
    form_class = EquipementForm
    template_name = 'equipement/equipement_add.html'
    permission_required = "MaintiTrack.can_add_equipement"
    success_url = reverse_lazy('decharge_add')

    def get_context_data(self, **kwargs):
        # On ajoute les formulaires des sous-types au contexte
        context = super().get_context_data(**kwargs)
        context['titre'] = 'Enregistrer un nouvel équipement'
        if self.request.POST:
            context['ordinateur_form'] = OrdinateurForm(self.request.POST)
            context['imprimante_form'] = ImprimanteForm(self.request.POST)
        else:
            context['ordinateur_form'] = OrdinateurForm()
            context['imprimante_form'] = ImprimanteForm()
        return context

    def form_valid(self, form):
        context = self.get_context_data()
        ordinateur_form = context['ordinateur_form']
        imprimante_form = context['imprimante_form']
        # On récupère les données du formulaire principal
        client = form.cleaned_data['client']
        marque = form.cleaned_data['marque']
        numSerie = form.cleaned_data['numSerie']
        type_equipement = form.cleaned_data['typeEquipement']
        # Vérification de doublon avant d'enregistrer
        equipement_existant = Equipement.objects.filter(
            client=client, marque=marque,
            numSerie=numSerie, typeEquipement=type_equipement
        ).first()
        if equipement_existant:
            messages.error(
                self.request,
                f"⚠️ L'équipement {marque} ({type_equipement}) existe déjà "
                f"pour {client.get_nom_complet()} (N°{equipement_existant.numSerie})."
            )
            return self.form_invalid(form)

        try:
            # transaction.atomic() → si une erreur survient, rien n'est sauvegardé en base
            with transaction.atomic():
                # On assigne automatiquement le réceptionniste connecté
                form.instance.receptionniste = self.request.user.employe_profile
                self.object = form.save()  

                if self.object.est_ordinateur():
                    if ordinateur_form.is_valid():
                        ordinateur = ordinateur_form.save(commit=False) 
                        ordinateur.equipement = self.object               
                        ordinateur.save()                              
                        messages.success(self.request, f"✅ Ordinateur {marque} enregistré pour {client.get_nom_complet()}")
                    else:
                        messages.warning(self.request, "⚠️ Erreur dans les détails de l'ordinateur")
                        return self.form_invalid(form)
                elif self.object.est_imprimante():
                    if imprimante_form.is_valid():
                        imprimante = imprimante_form.save(commit=False)
                        imprimante.equipement = self.object
                        imprimante.save()
                        messages.success(self.request, f"✅ Imprimante {marque} enregistrée pour {client.get_nom_complet()}")
                    else:
                        messages.warning(self.request, "⚠️ Erreur dans les détails de l'imprimante")
                        return self.form_invalid(form)

                return redirect(self.success_url)

        except Exception as e:
            messages.error(self.request, f"❌ Erreur lors de l'enregistrement : {str(e)}")
            return self.form_invalid(form)


class EquipementListView(ListView):
    model = Equipement
    template_name = 'equipement/equipement_list.html'
    context_object_name = 'equipements'
    paginate_by = 10

    def get_queryset(self):
        queryset = super().get_queryset()
        search = self.request.GET.get('q')  
        if search:
            queryset = queryset.filter(marque__icontains=search)
        return queryset.order_by('-register_at') 


class EquipementUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = Equipement
    form_class = EquipementForm
    pk_url_kwarg = 'pk'  # nom du paramètre dans l'URL qui correspond à la clé primaire
    template_name = 'equipement/equipement_update.html'
    permission_required = "MaintiTrack.change_equipement"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titre'] = f"Modifier l'équipement N°{self.object.numSerie}"
        return context

    def form_valid(self, form):
        self.object = form.save()
        messages.success(self.request, "✅ Équipement modifié avec succès")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('equipement_list')


class EquipementDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = Equipement
    template_name = 'equipement/equipement_delete.html'
    context_object_name = 'equipements'
    pk_url_kwarg = 'equipement_id'  # le paramètre dans l'URL s'appelle equipement_id (pas pk)
    permission_required = "MaintiTrack.delete_equipement"

    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        messages.success(request, f"✅ Équipement N°{self.object.numSerie} supprimé avec succès")
        return super().delete(request, *args, **kwargs)

    def get_success_url(self):
        return reverse_lazy('equipement_list')


class OrdinateurCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Ordinateur
    form_class = OrdinateurForm
    template_name = 'equipement/ordinateur_add.html'
    permission_required = "MaintiTrack.add_ordinateur"

    def dispatch(self, request, *args, **kwargs):
        # On récupère l'id de l'équipement depuis l'URL et on le stocke
        self.equipement_id = kwargs.get('equipement_id')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        try:
            equipement = Equipement.objects.get(pk=self.equipement_id)
            if not equipement.est_ordinateur():
                messages.error(self.request, "❌ Cet équipement n'est pas un ordinateur.")
                return redirect('equipement_list')
            form.instance.equipement = equipement 
            form.save()
            messages.success(self.request, f"✅ Ordinateur enregistré pour l'équipement N°{equipement.numSerie}")
            return redirect('ordinateur_list')
        except Equipement.DoesNotExist:
            messages.error(self.request, "❌ Équipement introuvable.")
            return redirect('equipement_list')

    def form_invalid(self, form):
        print("=== ERREURS FORMULAIRE ORDINATEUR ===", form.errors)
        messages.error(self.request, "❌ Veuillez corriger les erreurs ci-dessous.")
        return super().form_invalid(form)


class OrdinateurListView(ListView):
    model = Ordinateur
    template_name = 'equipement/ordinateur_list.html'
    context_object_name = 'ordinateurs'
    queryset = Ordinateur.objects.order_by('id')
    paginate_by = 15

class ImprimanteCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Imprimante
    form_class = ImprimanteForm
    template_name = 'equipement/imprimante_add.html'
    permission_required = "MaintiTrack.add_imprimante"

    def dispatch(self, request, *args, **kwargs):
        self.equipement_id = kwargs.get('equipement_id')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        try:
            equipement = Equipement.objects.get(pk=self.equipement_id)
            if not equipement.est_imprimante():
                messages.error(self.request, "❌ Cet équipement n'est pas une imprimante.")
                return redirect('equipement_list')
            form.instance.equipement = equipement
            form.save()
            messages.success(self.request, "✅ Imprimante enregistrée avec succès")
            return redirect('imprimante_list')
        except Equipement.DoesNotExist:
            messages.error(self.request, "❌ Équipement introuvable.")
            return redirect('equipement_list')

class ImprimanteListView(ListView):
    model = Imprimante
    template_name = 'equipement/imprimante_list.html'
    context_object_name = 'imprimantes'
    queryset = Imprimante.objects.all()
    paginate_by = 15

class ImprimanteUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = Imprimante
    form_class = ImprimanteForm
    template_name = 'equipement/imprimante_update.html'
    permission_required = "MaintiTrack.change_imprimante"

    def form_valid(self, form):
        self.object = form.save()
        messages.success(self.request, "✅ Imprimante modifiée avec succès")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('imprimante_list')

class ImprimanteDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = Imprimante
    template_name = 'equipement/imprimante_delete.html'
    permission_required = "MaintiTrack.delete_imprimante"
    success_url = reverse_lazy('equipement_list')

    def delete(self, request, *args, **kwargs):
        messages.success(request, "✅ Imprimante supprimée avec succès")
        return super().delete(request, *args, **kwargs)


# ============================================================
# PANNE
# ============================================================
class PanneCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Panne                                       
    form_class = PanneForm                                  
    success_url = reverse_lazy('panne_list')               
    template_name = 'panne/panne_add.html'              
    permission_required = "MaintiTrack.add_panne"  

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"✅ Panne enregistrée avec succès.")
        return response

    def form_invalid(self, form):
        print(form.errors)
        return super().form_invalid(form)

class PanneListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = Panne
    template_name = 'panne/panne_list.html'
    context_object_name = 'pannes'
    permission_required = "MaintiTrack.view_panne"
    paginate_by = 10
    queryset=Panne.objects.all().order_by('libelle') 

class PanneUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = Panne
    form_class = PanneForm
    context_object_name = 'pannes'
    template_name = 'panne/panne_update.html'
    permission_required = "MaintiTrack.change_panne"
    success_url = reverse_lazy('panne_list')

    def form_valid(self, form):
        messages.success(self.request, "✅ Panne modifiée avec succès.")
        return super().form_valid(form)


# ============================================================
# FICHE DE DECHARGE
# ============================================================

class FicheDechargeCreateView(LoginRequiredMixin, CreateView):
    model = FicheDecharge
    form_class = FicheDechargeForm
    template_name = 'decharge/decharge_add.html'
    permission_required = "MaintiTrack.can_create_ficheDecharge"
    success_url = reverse_lazy('decharge_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"✅ Fiche N°{self.object.numDecharge} créée avec succès.")

        buffer = io.BytesIO()       # on crée un "fichier" en mémoire (pas sur le disque)
        p = canvas.Canvas(buffer)   # on initialise le "crayon" qui va dessiner sur ce fichier

        # Titre de l'entreprise en vert
        p.setFont("Helvetica-Bold", 15)
        p.setFillColor(colors.green)
        p.drawString(2 * cm, 25 * cm, "Security First Cameroon  Sarl U")

        # Sous-titre
        p.setFont("Helvetica", 13)
        p.drawString(2 * cm, 24.5 * cm, "Fiche de décharge officielle")

        # Numéro de fiche
        p.setFont("Helvetica-Bold", 13)
        p.setFillColor(colors.green)
        p.drawString(2 * cm, 23.5 * cm, f"Fiche de décharge N° {self.object.numDecharge}")

        # Informations de la fiche en noir
        p.setFont("Helvetica", 12)
        p.setFillColor(colors.black)
        p.drawString(2 * cm, 22.5 * cm, f"Équipement : {self.object.equipement.numSerie}")
        p.drawString(2 * cm, 21.5 * cm, f"Marque : {self.object.equipement.marque}")
        p.drawString(2 * cm, 20.5 * cm, f"Panne : {self.object.panne.libelle}")
        p.drawString(2 * cm, 20.5 * cm, f"Description : {self.object.description}")
        p.drawString(2 * cm, 19.5 * cm, f"Date de réception : {self.object.dateJour.strftime('%d/%m/%Y')}")
        p.drawString(2 * cm, 18.5 * cm, f"Date de rendez-vous : {self.object.dateRdv.strftime('%d/%m/%Y')}")

        # Zones de signature
        p.setFont("Helvetica-Oblique", 12)
        p.drawString(2 * cm, 18 * cm, "Signature du client : ________________________")
        p.drawString(2 * cm, 17.2 * cm, "Signature du réceptionniste : __________________")

        # Pied de page
        p.setFont("Helvetica", 12)
        p.setFillColor(colors.grey)
        p.drawString(2 * cm, 2.5 * cm, "© 2026 - MaintiTrack  |  Security First Cameroon Sarl U")

        p.showPage()    
        p.save()        
        buffer.seek(0) 
        # On retourne le PDF comme fichier à télécharger
        return FileResponse(buffer, as_attachment=True, filename=f"decharge_{self.object.numDecharge}.pdf")

    def form_invalid(self, form):
        print("=== ERREURS FORMULAIRE ===", form.errors)
        messages.error(self.request, "❌ Veuillez corriger les erreurs ci-dessous.")
        return super().form_invalid(form)


class FicheDechargeListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = FicheDecharge
    template_name = 'decharge/decharge_list.html'
    context_object_name = 'decharges'
    permission_required = "MaintiTrack.can_view_ficheDecharge"
    paginate_by = 10

    def get_queryset(self):
        queryset = super().get_queryset()
        search = self.request.GET.get('q') 
        if search:
            queryset = queryset.filter(problemePose__icontains=search)
        return queryset.order_by('-dateJour')  

class FicheDechargeUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = FicheDecharge
    form_class = FicheDechargeForm
    context_object_name = 'decharges'
    template_name = 'decharge/decharge_update.html'
    permission_required = "MaintiTrack.can_edit_ficheDecharge"
    success_url = reverse_lazy('decharge_list')
    def form_valid(self, form):
        fiche = form.save(commit=False) 
        try:
            if fiche.technicien and fiche.est_en_attente():
                fiche.assigner_technicien(fiche.technicien)
            else:
                fiche.save()
            messages.success(self.request, f"✅ Fiche N°{fiche.numDecharge} mise à jour.")
        except ValueError as e:
            messages.error(self.request, f"❌ {e}")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "❌ Veuillez corriger les erreurs ci-dessous.")
        return super().form_invalid(form)


class FicheDechargeDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    model = FicheDecharge
    template_name = 'decharge/decharge_detail.html'
    context_object_name = 'decharges' 
    permission_required = "MaintiTrack.can_viewdetail_ficheDecharge"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        fiche = self.object
        context['est_terminee'] = fiche.est_terminee()
        context['est_en_cours'] = fiche.est_en_cours()
        context['est_en_attente'] = fiche.est_en_attente()
        return context


class FicheDechargeDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = FicheDecharge
    template_name = 'decharge/decharge_delete.html'
    permission_required = "MaintiTrack.can_delete_ficheDecharge"
    success_url = reverse_lazy('decharge_list')
    context_object_name = 'decharges'

    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()   
        num = self.object.numDecharge    
        response = super().delete(request, *args, **kwargs)  
        messages.success(request, f"✅ Fiche N°{num} supprimée avec succès.")
        return response


#===================================================
#API
#===================================================

#===================================================
#REPARATION
#===================================================
class ReparationListCreateView(generics.ListCreateAPIView):
    queryset = Reparation.objects.all()
    serializer_class = ReparationSerializer
    permission_classes = [EstTechnicien]    
    def get_queryset(self):
        return Reparation.objects.filter(
            devis__diagnostic__affectation__fiche__paiements__paid=True,
            devis__diagnostic__affectation__fiche__paiements__motif='Devis'
         ).distinct()
    def perform_create(self, serializer):
        devis = serializer.validated_data.get('devis')
        if not devis.is_paid:
            raise ValidationError("❌ Ce devis n'est pas encore payé.")
        serializer.save()  
        
class ReparationDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Reparation.objects.all()
    serializer_class = ReparationSerializer     
    permission_classes = [EstTechnicien]
    
    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return Reparation.objects.all()
        employe = user.employe_profile
        return Reparation.objects.filter(
            devis__diagnostic__affectation__technicien=employe
        )

#===================================================
#FICHERESTITUTION
#===================================================
class FicheRestitutionListCreateView(generics.ListCreateAPIView):
    queryset = FicheRestitution.objects.all()
    serializer_class = FicheRestitutionSerializer
    permission_classes = [EstReceptionniste]
      
        
class FicheRestitutionDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = FicheRestitution.objects.all()
    serializer_class = FicheRestitutionSerializer  
    permission_classes = [EstReceptionniste]
   
    
    