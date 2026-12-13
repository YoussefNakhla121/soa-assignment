import requests

import config


class ServiceDown(Exception):
    pass


def call_service(method, url, json=None):
    try:
        response = requests.request(
            method,
            url,
            json=json,
            timeout=config.TIMEOUT,
        )
    except requests.RequestException as exc:
        raise ServiceDown from exc

    try:
        body = response.json()
    except ValueError:
        body = None
    return response.status_code, body
