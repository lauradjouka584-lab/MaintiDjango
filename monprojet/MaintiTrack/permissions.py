from rest_framework.permissions import BasePermission


class EstTechnicien(BasePermission):
    def has_permission(self, request, view):
        return ( request.user.is_authenticated and 
               hasattr(request.user, 'employe_profile') and
               request.user.employe_profile.role =='technicien'
        )

class EstReceptionniste(BasePermission):
    def has_permission(self, request, view):
        return ( request.user.is_authenticated and 
               hasattr(request.user, 'employe_profile') and
               request.user.employe_profile.role =='recptionniste'
        )

class EstComptable(BasePermission):
    def has_permission(self, request, view):
        return ( request.user.is_authenticated and 
               hasattr(request.user, 'employe_profile') and
               request.user.employe_profile.role =='comptable'
        )

class EstDirecteur(BasePermission):
    def has_permission(self, request, view):
        return ( request.user.is_authenticated and 
               request.user.is_superuser
        )


