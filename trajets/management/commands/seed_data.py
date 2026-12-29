from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from trajets.models import Commune, Reservation, Trajet

COMMUNES = [
    "Abobo",
    "Adjamé",
    "Bingerville",
    "Cocody",
    "Koumassi",
    "Marcory",
    "Plateau",
    "Port-Bouët",
    "Treichville",
    "Yopougon",
]

TRAJETS_DATA = [
    (1, "Koné Ibrahim", "0701020304", "Yopougon", "Plateau", 1, 7, 0, 3, 500),
    (2, "Bamba Awa", "0505060708", "Abobo", "Cocody", 1, 7, 30, 4, 700),
    (3, "N'Guessan Serge", "0102030405", "Cocody", "Port-Bouët", 2, 18, 0, 2, 1500),
    (4, "Traoré Mariam", "0708091011", "Yopougon", "Cocody", 2, 6, 45, 4, 800),
    (5, "Kouassi Jean", "0545454545", "Marcory", "Plateau", 3, 7, 15, 3, 400),
    (6, "Diabaté Fanta", "0122334455", "Bingerville", "Plateau", 3, 6, 30, 2, 1000),
    (7, "Yao Patrick", "0777889900", "Abobo", "Adjamé", 4, 8, 0, 4, 300),
    (8, "Ouattara Salif", "0566778899", "Yopougon", "Treichville", 5, 17, 30, 3, 600),
]

RESERVATIONS_DATA = [
    (1, "Aka Prisca", "0711111111", 2),
    (1, "Gnagne Eric", "0522222222", 1),
    (2, "Sangaré Lassina", "0133333333", 2),
    (3, "Kra Désiré", "0744444444", 1),
    (4, "Doumbia Rokia", "0555555555", 3),
    (5, "Tanoh Ange", "0166666666", 1),
    (7, "Coulibaly Moussa", "0777777777", 2),
    (7, "Assi Bénédicte", "0588888888", 2),
]


class Command(BaseCommand):
    help = "Charge le jeu de données officiel CovoitIIT (communes, trajets et réservations)."

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help="Supprime les trajets et réservations existants avant d'insérer le jeu de données.",
        )

    def handle(self, *args, **options):
        if options['reset']:
            Reservation.objects.all().delete()
            Trajet.objects.all().delete()
            self.stdout.write("Anciens trajets et réservations supprimés.")

        if Trajet.objects.exists():
            self.stdout.write(
                self.style.WARNING(
                    "Des trajets existent déjà. Utilisez --reset pour réinitialiser le jeu de données."
                )
            )
            return

        communes_map = {}
        for nom in COMMUNES:
            commune, _ = Commune.objects.get_or_create(nom=nom)
            communes_map[nom] = commune

        tz = timezone.get_current_timezone()
        today = timezone.localdate()

        trajets_map = {}
        for num, conducteur, tel, dep, arr, jours, heure, minute, places, prix in TRAJETS_DATA:
            date_naive = datetime.combine(today + timedelta(days=jours), datetime.min.time()).replace(
                hour=heure,
                minute=minute,
            )
            date_depart = timezone.make_aware(date_naive, tz)
            trajet = Trajet(
                conducteur=conducteur,
                telephone=tel,
                depart=communes_map[dep],
                arrivee=communes_map[arr],
                date_depart=date_depart,
                places=places,
                prix=prix,
            )
            trajet.full_clean()
            trajet.save()
            trajets_map[num] = trajet

        for trajet_num, passager, tel, places in RESERVATIONS_DATA:
            reservation = Reservation(
                trajet=trajets_map[trajet_num],
                passager=passager,
                telephone=tel,
                places=places,
            )
            reservation.full_clean()
            reservation.save()

        User = get_user_model()
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@iit.ci', 'AdminIIT2026!')
        if not User.objects.filter(username='etudiant1').exists():
            User.objects.create_user('etudiant1', 'etudiant1@iit.ci', 'CovoitIIT2026!')
        if not User.objects.filter(username='etudiant2').exists():
            User.objects.create_user('etudiant2', 'etudiant2@iit.ci', 'CovoitIIT2026!')

        self.stdout.write(
            self.style.SUCCESS(
                f"Jeu de données chargé : {len(COMMUNES)} communes, "
                f"{len(TRAJETS_DATA)} trajets, {len(RESERVATIONS_DATA)} réservations."
            )
        )
