import requests
import logging

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.metals.models import Metal, MetalRate

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Fetch metal rates from MetalPriceAPI"

    def handle(self, *args, **kwargs):

        api_url = "https://api.metalpriceapi.com/v1/latest"
        api_key = "f1b445e79e68f9b621be88edb05fd35c"

        params = {
            "api_key": api_key,
            "base": "USD",
            "currencies": "XAU,XAG"
        }

        try:
            response = requests.get(api_url, params=params)

            if response.status_code != 200:
                self.stdout.write(self.style.ERROR("API request failed"))
                return

            data = response.json()

            rates = data.get("rates", {})

            # Loop through metals stored in your DB
            metals = Metal.objects.filter(is_active=True)

            for metal in metals:

                api_rate = rates.get(metal.code)

                if not api_rate:
                    continue

                # Convert rate (example conversion)
                rate_value = 1 / api_rate

                MetalRate.objects.create(
                    metal=metal,
                    rate=rate_value,
                    effective_date=timezone.now(),
                    source="API",
                    api_response=data
                )

                self.stdout.write(
                    f"{metal.name} rate updated: {rate_value}"
                )

            self.stdout.write(
                self.style.SUCCESS("Metal rates updated successfully")
            )

        except Exception as e:
            logger.error(f"Error fetching metal rates: {str(e)}")
            self.stdout.write(self.style.ERROR("Error fetching metal rates"))