from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.db.models import Avg, Count, F, Sum
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import InscriptionForm, RechercheForm, ReservationForm, TrajetForm
from .models import Commune, Reservation, Trajet


def liste_trajets(request):
    trajets = (
        Trajet.objects.filter(date_depart__gt=timezone.now())
        .select_related('depart', 'arrivee', 'proprietaire')
        .annotate(nb_places_reservees=Coalesce(Sum('reservations__places'), 0))
        .order_by('date_depart')
    )

    form = RechercheForm(request.GET or None)
    if form.is_valid():
        depart = form.cleaned_data.get('depart')
        arrivee = form.cleaned_data.get('arrivee')
        date = form.cleaned_data.get('date')
        prix_max = form.cleaned_data.get('prix_max')

        if depart:
            trajets = trajets.filter(depart=depart)
        if arrivee:
            trajets = trajets.filter(arrivee=arrivee)
        if date:
            trajets = trajets.filter(date_depart__date=date)
        if prix_max is not None:
            trajets = trajets.filter(prix__lte=prix_max)

    recherche_active = any(
        request.GET.get(champ) for champ in ('depart', 'arrivee', 'date', 'prix_max')
    )

    return render(
        request,
        'trajets/liste.html',
        {
            'trajets': trajets,
            'form': form,
            'recherche_active': recherche_active,
        },
    )


def detail_trajet(request, pk):
    trajet = get_object_or_404(
        Trajet.objects.select_related('depart', 'arrivee', 'proprietaire'),
        pk=pk,
    )
    reservations = trajet.reservations.select_related('utilisateur').all()

    if request.method == 'POST':
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())

        if trajet.complet:
            messages.error(request, "Ce trajet est complet.")
            return redirect(trajet.get_absolute_url())

        form = ReservationForm(
            request.POST,
            trajet=trajet,
            utilisateur=request.user,
        )
        if form.is_valid():
            reservation = form.save(commit=False)
            reservation.trajet = trajet
            reservation.utilisateur = request.user
            reservation.save()
            messages.success(
                request,
                f"Réservation confirmée pour {reservation.passager} "
                f"({reservation.places} place(s)).",
            )
            return redirect(trajet.get_absolute_url())
    else:
        initial = {}
        if request.user.is_authenticated:
            initial['passager'] = request.user.get_full_name() or request.user.username
        form = ReservationForm(
            trajet=trajet,
            utilisateur=request.user if request.user.is_authenticated else None,
            initial=initial,
        )

    peut_modifier = (
        request.user.is_authenticated and trajet.proprietaire_id == request.user.id
    )

    return render(
        request,
        'trajets/detail.html',
        {
            'trajet': trajet,
            'reservations': reservations,
            'form': form,
            'peut_modifier': peut_modifier,
        },
    )


@login_required
def creer_trajet(request):
    if request.method == 'POST':
        form = TrajetForm(request.POST)
        if form.is_valid():
            trajet = form.save(commit=False)
            trajet.proprietaire = request.user
            trajet.save()
            messages.success(request, "Votre trajet a été publié avec succès.")
            return redirect(trajet.get_absolute_url())
    else:
        initial = {
            'conducteur': request.user.get_full_name() or request.user.username,
        }
        form = TrajetForm(initial=initial)

    return render(
        request,
        'trajets/formulaire.html',
        {
            'form': form,
            'mode': 'creation',
        },
    )


@login_required
def modifier_trajet(request, pk):
    trajet = get_object_or_404(Trajet, pk=pk)
    if trajet.proprietaire_id != request.user.id:
        raise PermissionDenied

    if request.method == 'POST':
        form = TrajetForm(request.POST, instance=trajet)
        if form.is_valid():
            form.save()
            messages.success(request, "Le trajet a été modifié avec succès.")
            return redirect(trajet.get_absolute_url())
    else:
        form = TrajetForm(instance=trajet)

    return render(
        request,
        'trajets/formulaire.html',
        {
            'form': form,
            'trajet': trajet,
            'mode': 'modification',
        },
    )


@login_required
def annuler_reservation(request, pk):
    reservation = get_object_or_404(
        Reservation.objects.select_related('trajet', 'trajet__depart', 'trajet__arrivee'),
        pk=pk,
    )
    if (
        reservation.utilisateur_id is not None
        and reservation.utilisateur_id != request.user.id
        and not request.user.is_staff
    ):
        raise PermissionDenied

    if request.method == 'POST':
        trajet_url = reservation.trajet.get_absolute_url()
        passager = reservation.passager
        reservation.delete()
        messages.success(request, f"La réservation de {passager} a été annulée.")
        return redirect(trajet_url)

    return render(
        request,
        'trajets/confirmer_annulation.html',
        {'reservation': reservation},
    )


def statistiques(request):
    nb_trajets = Trajet.objects.count()
    prix_moyen = Trajet.objects.aggregate(moyenne=Avg('prix'))['moyenne'] or 0
    total_places_reservees = (
        Reservation.objects.aggregate(total=Sum('places'))['total'] or 0
    )
    montant_total = (
        Reservation.objects.aggregate(total=Sum(F('places') * F('trajet__prix')))[
            'total'
        ]
        or 0
    )
    par_commune = (
        Commune.objects.annotate(nb_trajets=Count('departs'))
        .filter(nb_trajets__gt=0)
        .order_by('-nb_trajets', 'nom')
    )

    return render(
        request,
        'trajets/statistiques.html',
        {
            'nb_trajets': nb_trajets,
            'prix_moyen': prix_moyen,
            'total_places_reservees': total_places_reservees,
            'montant_total': montant_total,
            'par_commune': par_commune,
        },
    )


@login_required
def mon_espace(request):
    mes_trajets = (
        request.user.trajets.select_related('depart', 'arrivee')
        .annotate(nb_places_reservees=Coalesce(Sum('reservations__places'), 0))
        .order_by('-date_depart')
    )
    mes_reservations = (
        request.user.reservations.select_related(
            'trajet', 'trajet__depart', 'trajet__arrivee'
        )
        .order_by('-cree_le')
    )

    return render(
        request,
        'trajets/mon_espace.html',
        {
            'mes_trajets': mes_trajets,
            'mes_reservations': mes_reservations,
        },
    )


def inscription(request):
    if request.user.is_authenticated:
        return redirect('trajets:liste')

    if request.method == 'POST':
        form = InscriptionForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                f"Bienvenue {user.username} ! Votre compte a été créé avec succès.",
            )
            return redirect('trajets:liste')
    else:
        form = InscriptionForm()

    return render(request, 'registration/inscription.html', {'form': form})
