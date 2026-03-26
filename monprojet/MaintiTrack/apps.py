from django.apps import AppConfig

class MaintitrackConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'MaintiTrack'

    def ready(self): # fonction exécutée au démarrage du serveur
        # Importer les signaux pour que Django les active au démarrage
        import MaintiTrack.signals