import requests
from config import config
from utils.retry import retry_on_failure


class StripeClient:
    """Low-level HTTP client for Stripe API. All methods return (response, json_body)."""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(config.auth_headers)
        self.base_url = config.base_url
        self.timeout = config.timeout

    def _url(self, path: str) -> str:
        return f"{self.base_url}/{path.lstrip('/')}"

    @retry_on_failure(max_retries=2, delay=0.5)
    def post(self, path: str, data: dict = None) -> requests.Response:
        return self.session.post(self._url(path), data=data, timeout=self.timeout)

    @retry_on_failure(max_retries=2, delay=0.5)
    def get(self, path: str, params: dict = None) -> requests.Response:
        return self.session.get(self._url(path), params=params, timeout=self.timeout)


class CustomerClient:
    def __init__(self, http: StripeClient):
        self.http = http

    def create(self, **kwargs) -> requests.Response:
        return self.http.post("/customers", data=kwargs)

    def fetch(self, customer_id: str) -> requests.Response:
        return self.http.get(f"/customers/{customer_id}")


class PaymentIntentClient:
    def __init__(self, http: StripeClient):
        self.http = http

    def create(self, **kwargs) -> requests.Response:
        return self.http.post("/payment_intents", data=kwargs)

    def fetch(self, pi_id: str) -> requests.Response:
        return self.http.get(f"/payment_intents/{pi_id}")

    def confirm(self, pi_id: str, **kwargs) -> requests.Response:
        return self.http.post(f"/payment_intents/{pi_id}/confirm", data=kwargs)

    def capture(self, pi_id: str, **kwargs) -> requests.Response:
        return self.http.post(f"/payment_intents/{pi_id}/capture", data=kwargs)


class StripeAPI:
    """Facade exposing all Stripe resource clients."""

    def __init__(self):
        self._http = StripeClient()
        self.customers = CustomerClient(self._http)
        self.payment_intents = PaymentIntentClient(self._http)
