from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = "accounts"

    def ready(self):
        # Connects the profile-creation signal when the app registry loads.
        from . import signals  # noqa: F401
