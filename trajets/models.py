from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Sum
from django.urls import reverse
from django.utils import timezone

valider_telephone_ivoirien = RegexValidator(
    regex=r'^(01|05|07|21|25|27)[0-9]{8}\Z',
    message=(
        "Numéro ivoirien invalide : 10 chiffres sans espace commençant par "
        "01, 05, 07, 21, 25 ou 27."
    ),
)


class Commune(models.Model):
    nom = models.CharField(max_length=50, unique=True, verbose_name="Nom")

    class Meta:
        ordering = ['nom']
        verbose_name = "Commune"
        verbose_name_plural = "Communes"

    def __str__(self):
        return self.nom


class Trajet(models.Model):
    conducteur = models.CharField(max_length=80, verbose_name="Conducteur")
    telephone = models.CharField(
        max_length=15,
        validators=[valider_telephone_ivoirien],
        verbose_name="Téléphone",
    )
    depart = models.ForeignKey(
        Commune,
        on_delete=models.PROTECT,
        related_name='departs',
        verbose_name="Commune de départ",
    )
    arrivee = models.ForeignKey(
        Commune,
        on_delete=models.PROTECT,
        related_name='arrivees',
        verbose_name="Commune d'arrivée",
    )
    date_depart = models.DateTimeField(verbose_name="Date et heure de départ")
    places = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(6)],
        verbose_name="Nombre de places",
    )
    prix = models.PositiveIntegerField(
        validators=[MaxValueValidator(5000)],
        verbose_name="Prix par place (FCFA)",
    )
    commentaire = models.TextField(blank=True, verbose_name="Commentaire")
    cree_le = models.DateTimeField(auto_now_add=True, verbose_name="Créé le")
    proprietaire = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='trajets',
        verbose_name="Propriétaire",
    )

    class Meta:
        ordering = ['date_depart']
        verbose_name = "Trajet"
        verbose_name_plural = "Trajets"

    def __str__(self):
        return f"{self.depart} → {self.arrivee} ({self.conducteur})"

    def get_absolute_url(self):
        return reverse('trajets:detail', kwargs={'pk': self.pk})

    @property
    def places_reservees(self):
        if not self.pk:
            return 0
        return self.reservations.aggregate(total=Sum('places'))['total'] or 0

    @property
    def places_restantes(self):
        if self.places is None:
            return 0
        return max(0, self.places - self.places_reservees)

    @property
    def complet(self):
        return self.places_restantes <= 0

    def clean(self):
        super().clean()
        errors = {}

        if self.depart_id and self.arrivee_id and self.depart_id == self.arrivee_id:
            errors['arrivee'] = "La commune d'arrivée doit être différente du départ."

        if self.date_depart and self.date_depart <= timezone.now():
            errors['date_depart'] = "Le départ doit être dans le futur."

        if errors:
            raise ValidationError(errors)


class Reservation(models.Model):
    trajet = models.ForeignKey(
        Trajet,
        on_delete=models.CASCADE,
        related_name='reservations',
        verbose_name="Trajet",
    )
    passager = models.CharField(max_length=80, verbose_name="Passager")
    telephone = models.CharField(
        max_length=15,
        validators=[valider_telephone_ivoirien],
        verbose_name="Téléphone",
    )
    places = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name="Nombre de places",
    )
    cree_le = models.DateTimeField(auto_now_add=True, verbose_name="Créé le")
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reservations',
        verbose_name="Utilisateur",
    )

    class Meta:
        ordering = ['cree_le']
        verbose_name = "Réservation"
        verbose_name_plural = "Réservations"

    def __str__(self):
        return f"{self.passager} ({self.places} place(s)) - {self.trajet}"

    def clean(self):
        super().clean()
        errors = {}

        if (
            self.utilisateur_id
            and self.trajet_id
            and self.trajet.proprietaire_id
            and self.utilisateur_id == self.trajet.proprietaire_id
        ):
            errors['__all__'] = "Vous ne pouvez pas réserver une place sur votre propre trajet."

        if self.trajet_id and self.places:
            deja_reservees = (
                self.trajet.reservations.exclude(pk=self.pk).aggregate(
                    total=Sum('places')
                )['total']
                or 0
            )
            restantes = max(0, self.trajet.places - deja_reservees)
            if self.places > restantes:
                errors['places'] = f"Il ne reste que {restantes} place(s) sur ce trajet."

        if errors:
            raise ValidationError(errors)
