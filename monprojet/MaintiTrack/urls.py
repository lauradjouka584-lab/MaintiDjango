from django.urls import path
from . import views 
from django.contrib.auth import views as auth_views
from MaintiTrack.views import ClientListView,ClientCreateView,ClientUpdateView, ClientDetailView, ClientDeleteView,  EquipementCreateView, EquipementListView,EquipementUpdateView, EquipementDeleteView,OrdinateurListView,ImprimanteListView,ImprimanteDeleteView,PanneListView,PanneCreateView,PanneUpdateView,FicheDechargeCreateView,FicheDechargeListView,FicheDechargeUpdateView, FicheDechargeDeleteView, FicheDechargeDetailView, PaiementCreateView, PaiementListView, PaiementUpdateView,  PaiementDetailView, PaiementDeleteView, DiagnosticListView,DiagnosticCreateView,DiagnosticUpdateView, DiagnosticDetailView, DiagnosticDeleteView,DeviListView,DeviCreateView,DeviUpdateView, DeviDetailView, DeviDeleteView,affecter_technicien,AffectationUpdateView, PieceListView,PieceCreateView,PieceUpdateView,PieceDeleteView, ReparationListCreateView,ReparationDetailView,FicheRestitutionListCreateView,FicheRestitutionDetailView


urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout_view'),
    path('register/', views.register_view, name='register_view'),


     # Noms standards requis par Django
    path('reset_password/', auth_views.PasswordResetView.as_view(template_name='registration/password_reset.html'), name='password_reset'),
    path('reset_password_sent/', auth_views.PasswordResetDoneView.as_view(template_name='registration/password_reset_sent.html'), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='registration/password_reset_form.html'), name='password_reset_confirm'),
    path('reset_password_complete/', auth_views.PasswordResetCompleteView.as_view(template_name='registration/password_reset_done.html'), name='password_reset_complete'),


# concernant le directeur(superuser)
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('fiche/<int:pk>/affecte/', views.affecter_technicien, name='affectation_technicien'),
    path('diagnostic/<int:pk>/update/', AffectationUpdateView.as_view(), name='affectation_update'),
    path('devi/<int:pk>/approuver/', views.approuver_devis, name='devis_approuver'),


# ----------------------------------------------------------technicien----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
    path('technicien/<str:matricule>/', views.espace_technicien, name='espace_technicien'),
# ----------------------------------------------------------diagnostic----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
    path('diagnosticadd/', DiagnosticCreateView.as_view(), name='diagnostic_add'),
    path('diagnosticlist/', DiagnosticListView.as_view(), name='diagnostic_list'),
    path('diagnostic/<int:pk>/update/', DiagnosticUpdateView.as_view(), name='diagnostic_update'),
    path('diagnostic/<int:pk>/detail/', DiagnosticDetailView.as_view(), name='diagnostic_detail'),
    path('diagnostic/<int:pk>/delete/', DiagnosticDeleteView.as_view(), name='diagnostic_delete'),
# ----------------------------------------------------------piece----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
    path('pieceadd/', PieceCreateView.as_view(), name='piece_add'),
    path('piecelist/', PieceListView.as_view(), name='piece_list'),
    path('piece/<int:pk>/update/', PieceUpdateView.as_view(), name='piece_update'),
    path('piece/<int:pk>/delete/', PieceDeleteView.as_view(), name='piece_delete'),
#-------------------------------------devi--------------------------------------------------------------------------------------
    path('devilist/', DeviListView.as_view(), name='devi_list'),
    path('deviadd/', DeviCreateView.as_view(), name='devi_add'),
    path('devi/<int:pk>/update/', DeviUpdateView.as_view(), name='devi_update'),
    path('devi/<int:pk>/detail/', DeviDetailView.as_view(), name='devi_detail'),
    path('devi/<int:pk>/delete/', DeviDeleteView.as_view(), name='devi_delete'),


# ----------------------------------------------------------comptable----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
    path('comptable/<str:matricule>/', views.espace_comptable, name='espace_comptable'),
# ----------------------------------------------------------paiement----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
    path('paiementadd/', PaiementCreateView.as_view(), name='paiement_add'),
    path('paiementlist/', PaiementListView.as_view(), name='paiement_list'),
    path('paiement/<int:pk>/update/', PaiementUpdateView.as_view(), name='paiement_update'),
    path('paiement/<int:pk>/detail/', PaiementDetailView.as_view(), name='paiement_detail'),
    path('paiement/<int:pk>/delete/', PaiementDeleteView.as_view(), name='paiement_delete'),
    

#-----------------------------------------receptionniste-------------------------------------------------------------------------------------
    path('receptionniste/<str:matricule>/', views.espace_receptionniste, name='espace_receptionniste'),
#-------------------------------------client--------------------------------------------------------------------------------------
    path('clientlist/', ClientListView.as_view(), name='client_list'),
    path('clientadd/', ClientCreateView.as_view(), name='client_add'),
    path('client/<int:pk>/update/', ClientUpdateView.as_view(), name='client_update'),
    path('client/<int:pk>/detail/', ClientDetailView.as_view(), name='client_detail'),
    path('client/<int:pk>/delete/', ClientDeleteView.as_view(), name='client_delete'),
#----------------------------------------------------------------Equipements--------------------------------------------------------------------------------------
    path('equipementadd/', EquipementCreateView.as_view(), name='equipement_add'),
    path('equipementlist/', EquipementListView.as_view(), name='equipement_list'),
    path('equipement/<int:pk>/update/', EquipementUpdateView.as_view(), name='equipement_update'),
    path('equipement/<int:equipement_id>/delete/', EquipementDeleteView.as_view(), name='equipement_delete'),
    path('ordinateurlist/', OrdinateurListView.as_view(), name='ordinateur_list'),
    path('imprimantelist/', ImprimanteListView.as_view(), name='imprimante_list'),
    path('imprimante/<int:pk>/delete/', ImprimanteDeleteView.as_view(), name='imprimante_delete'),
# ----------------------------------------------------------panne----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
    path('panneadd/', PanneCreateView.as_view(), name='panne_add'),
    path('pannelist/', PanneListView.as_view(), name='panne_list'),
    path('panne/<int:pk>/update/', PanneUpdateView.as_view(), name='panne_update'),
#--------------------------------------------------------FicheDecharge-----------------------------------------------------------------------------------------------------------------------
    path('dechargeadd/', FicheDechargeCreateView.as_view(), name='decharge_add'),
    path('dechargelist/', FicheDechargeListView.as_view(), name='decharge_list'),
    path('decharge/<int:pk>/update/', FicheDechargeUpdateView.as_view(), name='decharge_update'),
    path('decharge/<int:pk>/delete/', FicheDechargeDeleteView.as_view(), name='decharge_delete'),
    path('decharge/<int:pk>/detail/', FicheDechargeDetailView.as_view(), name='decharge_detail'),
    path('decharge/<int:pk>/traiter/', views.fiche_traiter, name='fiche_traiter'),

    path('api/reparations/',ReparationListCreateView.as_view(),name='api_reparation_list'),
    path('api/reparations/<int:pk>/',ReparationDetailView.as_view(),name='api_reparation_detail'),
    path('api/restitutions/',FicheRestitutionListCreateView.as_view(),name='api_restitution_list'),
    path('api/restitutions/<int:pk>/',FicheRestitutionDetailView.as_view(),name='api_restitution_detail'),

]





