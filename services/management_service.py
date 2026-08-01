from repositories.client_repository import ClientRepository
from repositories.product_repository import ProductRepository
from repositories.provider_repository import ProviderRepository
from repositories.settings_repository import SettingsRepository


class ManagementService:
    def __init__(self) -> None:
        self.clients = ClientRepository()
        self.products = ProductRepository()
        self.providers = ProviderRepository()
        self.settings = SettingsRepository()

    def create_client(self, data: dict) -> int:
        if not data.get("nombre", "").strip():
            raise ValueError("Ingrese el nombre del cliente.")
        return self.clients.create(data)

    def create_product(self, data: dict) -> int:
        if not data.get("tipo", "").strip():
            raise ValueError("Ingrese el tipo de producto.")
        return self.products.create(data)

    def create_provider(self, data: dict) -> int:
        if not data.get("nombre", "").strip():
            raise ValueError("Ingrese el nombre del proveedor.")
        return self.providers.create(data)