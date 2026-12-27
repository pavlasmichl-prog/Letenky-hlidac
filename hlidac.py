import os
import time
import smtplib
from datetime import date, timedelta
from email.message import EmailMessage
from fast_flights import FlightData, Passengers, get_flights

ORIGIN = "PRG"
DESTINATION = "LCA"
TRIP_DAYS = 13
MAX_PRICE = 4500
ONLY_DIRECT = False
START_DATE = date(2027, 9, 1)
LAST_DEPARTURE = date(2027, 10, 18)

ADULTS = 2
CHILDREN = 2  # V případě potřeby upravte podle složení posádky

EMAIL_SENDER = os.environ["EMAIL_SENDER"]
EMAIL_PASSWORD = os.environ["EMAIL_PASSWORD"]
EMAIL_RECEIVER = os.environ["EMAIL_RECEIVER"]


def send_email(deals: list[str]) -> None:
    msg = EmailMessage()
    msg["Subject"] = f"Levné letenky {ORIGIN} -> {DESTINATION} ({len(deals)} termínů)"
    msg["From"] = EMAIL_SENDER
    msg["To"] = EMAIL_RECEIVER
    body = (
        f"Nalezené {TRIP_DAYS}denní termíny pod limitem {MAX_PRICE}:\n\n"
        + "\n".join(deals)
        + "\n\nZkontrolujte ceny na Google Flights: https://www.google.com/travel/flights"
    )
    msg.set_content(body)

    with smtplib.SMTP_SSL("smtp.seznam.cz", 465) as smtp:
        smtp.login(EMAIL_SENDER, EMAIL_PASSWORD)
        smtp.send_message(msg)


def main() -> None:
    deals = []
    current = START_DATE
    passengers = Passengers(adults=ADULTS, children=CHILDREN)

    while current <= LAST_DEPARTURE:
        ret = current + timedelta(days=TRIP_DAYS)
        try:
            result = get_flights(
                flight_data=[
                    FlightData(date=current.isoformat(), from_airport=ORIGIN, to_airport=DESTINATION),
                    FlightData(date=ret.isoformat(), from_airport=DESTINATION, to_airport=ORIGIN),
                ],
                trip="round-trip",
                seat="economy",
                passengers=passengers,
                fetch_mode="local",
            )
            if result.flights:
                for flight in result.flights:
                    if ONLY_DIRECT and flight.stops != 0:
                        continue
                    digits = "".join(filter(str.isdigit, str(flight.price or "")))
                    if digits and int(digits) <= MAX_PRICE:
                        deals.append(
                            f"• {current} až {ret} | Cena: {flight.price} | {flight.name} (přestupy: {flight.stops})"
                        )
                        break
        except Exception as e:
            print(f"Chyba pro {current}: {e}")

        time.sleep(1.5)
        current += timedelta(days=1)

    if deals:
        send_email(deals)
        print(f"Odesláno {len(deals)} nabídek na e-mail.")
    else:
        print("Dnes žádné letenky pod nastaveným limitem.")


if __name__ == "__main__":
    main()
