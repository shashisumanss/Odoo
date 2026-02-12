# Base URL for Bancontact API in preproduction (test) environment
API_URLS = {
    'production': {
        'merchant': 'https://merchant.api.bancontact.net',
        'jwks': 'https://jwks.bancontact.net',
        'qrcode': 'https://qrcodegenerator.api.bancontact.net/qrcode',
    },
    'preprod': {
        'merchant': 'https://merchant.api.preprod.bancontact.net',
        'jwks': 'https://jwks.preprod.bancontact.net',
        'qrcode': 'https://qrcodegenerator.api.preprod.bancontact.net/qrcode',
    },
}


# Bancontact only supports payments in euros
SUPPORTED_CURRENCIES = ("EUR",)

# Critical JOSE headers used for JWS validation in Bancontact callbacks
ISS_KEY = "https://payconiq.com/iss"
ISS_VALUE = "Payconiq"
IAT_KEY = "https://payconiq.com/iat"
JTI_KEY = "https://payconiq.com/jti"
PATH_KEY = "https://payconiq.com/path"
SUB_KEY = "https://payconiq.com/sub"

# Time (in hours) to cache the JWKS to avoid frequent network requests
JWKS_TTL = 12
