from rest_framework.authentication import TokenAuthentication


class BearerTokenAuthentication(TokenAuthentication):
    """Allow DRF token authentication using Bearer tokens."""
    keyword = 'Bearer'
