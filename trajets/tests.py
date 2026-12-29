from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import ReservationForm
from .models import Commune, Reservation, Trajet

User = get_user_model()


class ModelValidationTests(TestCase):
    def setUp(self):
        self.yopougon = Commune.objects.create(nom="Yopougon")
        self.plateau = Commune.objects.create(nom="Plateau")
        self.futur = timezone.now() + timedelta(days=2)

    def test_regle_r1_commune_identique_refusee(self):
        trajet = Trajet(
            conducteur="Koné Ibrahim",
            telephone="0701020304",
            depart=self.yopougon,
            arrivee=self.yopougon,
            date_depart=self.futur,
            places=3,
            prix=500,
        )
        with self.assertRaises(ValidationError) as ctx:
            trajet.full_clean()
        self.assertIn('arrivee', ctx.exception.message_dict)
        self.assertIn(
            "La commune d'arrivée doit être différente du départ.",
            ctx.exception.message_dict['arrivee'],
        )

    def test_regle_r2_date_passee_refusee(self):
        trajet = Trajet(
            conducteur="Koné Ibrahim",
            telephone="0701020304",
            depart=self.yopougon,
            arrivee=self.plateau,
            date_depart=timezone.now() - timedelta(days=1),
            places=3,
            prix=500,
        )
        with self.assertRaises(ValidationError) as ctx:
            trajet.full_clean()
        self.assertIn('date_depart', ctx.exception.message_dict)
        self.assertIn(
            "Le départ doit être dans le futur.",
            ctx.exception.message_dict['date_depart'],
        )

    def test_regle_r3_telephones_invalides_refuses(self):
        for tel in ("0901020304", "070102030", "07 01 02 03"):
            trajet = Trajet(
                conducteur="Test",
                telephone=tel,
                depart=self.yopougon,
                arrivee=self.plateau,
                date_depart=self.futur,
                places=2,
                prix=500,
            )
            with self.subTest(telephone=tel):
                with self.assertRaises(ValidationError) as ctx:
                    trajet.full_clean()
                self.assertIn('telephone', ctx.exception.message_dict)

    def test_regle_r4_depassement_places_message_exact(self):
        trajet = Trajet.objects.create(
            conducteur="Traoré Mariam",
            telephone="0708091011",
            depart=self.yopougon,
            arrivee=self.plateau,
            date_depart=self.futur,
            places=4,
            prix=800,
        )
        Reservation.objects.create(
            trajet=trajet,
            passager="Doumbia Rokia",
            telephone="0555555555",
            places=3,
        )
        form = ReservationForm(
            data={
                'passager': 'Kouamé Paul',
                'telephone': '0712345678',
                'places': 2,
            },
            trajet=trajet,
        )
        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.errors['places'],
            ["Il ne reste que 1 place(s) sur ce trajet."],
        )


class ValeursControleEtDemoTests(TestCase):
    def setUp(self):
        call_command('seed_data', reset=True)
        self.user_a = User.objects.get(username='etudiant1')
        self.user_b = User.objects.get(username='etudiant2')

    def test_10_valeurs_de_controle(self):
        # 1. Trajets à venir sur l'accueil : 8, dont 2 « Complet » (Koné Ibrahim, Yao Patrick)
        resp = self.client.get(reverse('trajets:liste'))
        self.assertEqual(resp.status_code, 200)
        trajets = list(resp.context['trajets'])
        self.assertEqual(len(trajets), 8)
        complets = sorted(t.conducteur for t in trajets if t.complet)
        self.assertEqual(complets, ["Koné Ibrahim", "Yao Patrick"])

        # 2. Places restantes, trajet de Traoré Mariam : 1 sur 4
        mariam = Trajet.objects.get(conducteur="Traoré Mariam")
        self.assertEqual(mariam.places_restantes, 1)
        self.assertEqual(mariam.places, 4)

        # 3. Recherche départ Yopougon : 3 trajets
        yopougon = Commune.objects.get(nom="Yopougon")
        plateau = Commune.objects.get(nom="Plateau")
        r3 = self.client.get(reverse('trajets:liste'), {'depart': yopougon.pk})
        self.assertEqual(len(r3.context['trajets']), 3)

        # 4. Départ Yopougon et prix maximum 600 : 2 trajets
        r4 = self.client.get(
            reverse('trajets:liste'), {'depart': yopougon.pk, 'prix_max': 600}
        )
        self.assertEqual(len(r4.context['trajets']), 2)

        # 5. Arrivée Plateau : 3 trajets
        r5 = self.client.get(reverse('trajets:liste'), {'arrivee': plateau.pk})
        self.assertEqual(len(r5.context['trajets']), 3)

        # 6. Prix maximum 500 : 3 trajets
        r6 = self.client.get(reverse('trajets:liste'), {'prix_max': 500})
        self.assertEqual(len(r6.context['trajets']), 3)

        # 7 à 10. Page statistiques
        stats = self.client.get(reverse('trajets:statistiques'))
        self.assertEqual(stats.status_code, 200)
        self.assertEqual(stats.context['nb_trajets'], 8)
        self.assertEqual(stats.context['prix_moyen'], 725)
        self.assertEqual(stats.context['total_places_reservees'], 14)
        self.assertEqual(stats.context['montant_total'], 8400)
        top_commune = stats.context['par_commune'][0]
        self.assertEqual(top_commune.nom, "Yopougon")
        self.assertEqual(top_commune.nb_trajets, 3)

    def test_essais_validation_demonstration(self):
        self.client.force_login(self.user_a)
        mariam = Trajet.objects.get(conducteur="Traoré Mariam")

        # Réserver 2 places sur Traoré Mariam : refus + saisie conservée
        resp = self.client.post(
            reverse('trajets:detail', kwargs={'pk': mariam.pk}),
            {'passager': 'Koffi Junior', 'telephone': '0712345678', 'places': 2},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Il ne reste que 1 place(s) sur ce trajet.")
        self.assertContains(resp, 'Koffi Junior')

        # Réserver 1 place sur Traoré Mariam : succès puis Complet et plus de formulaire (R5)
        resp_ok = self.client.post(
            reverse('trajets:detail', kwargs={'pk': mariam.pk}),
            {'passager': 'Koffi Junior', 'telephone': '0712345678', 'places': 1},
            follow=True,
        )
        self.assertEqual(resp_ok.status_code, 200)
        mariam.refresh_from_db()
        self.assertTrue(mariam.complet)
        self.assertContains(resp_ok, "Complet")
        self.assertNotContains(resp_ok, "Confirmer la réservation")

        # Publier Yopougon -> Yopougon : refus sur arrivée
        yop = Commune.objects.get(nom="Yopougon")
        plateau = Commune.objects.get(nom="Plateau")
        demain = (timezone.localtime() + timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')
        hier = (timezone.localtime() - timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')

        r_r1 = self.client.post(
            reverse('trajets:nouveau'),
            {
                'conducteur': 'Test R1',
                'telephone': '0701020304',
                'depart': yop.pk,
                'arrivee': yop.pk,
                'date_depart': demain,
                'places': 3,
                'prix': 500,
                'commentaire': '',
            },
        )
        self.assertFormError(
            r_r1.context['form'],
            'arrivee',
            "La commune d'arrivée doit être différente du départ.",
        )

        # Publier un trajet daté d'hier : refus sur date_depart
        r_r2 = self.client.post(
            reverse('trajets:nouveau'),
            {
                'conducteur': 'Test R2',
                'telephone': '0701020304',
                'depart': yop.pk,
                'arrivee': plateau.pk,
                'date_depart': hier,
                'places': 3,
                'prix': 500,
                'commentaire': '',
            },
        )
        self.assertFormError(
            r_r2.context['form'],
            'date_depart',
            "Le départ doit être dans le futur.",
        )

        # Saisir le téléphone 0901020304 : refus
        r_r3 = self.client.post(
            reverse('trajets:nouveau'),
            {
                'conducteur': 'Test R3',
                'telephone': '0901020304',
                'depart': yop.pk,
                'arrivee': plateau.pk,
                'date_depart': demain,
                'places': 3,
                'prix': 500,
                'commentaire': '',
            },
        )
        self.assertIn('telephone', r_r3.context['form'].errors)

    def test_bonus_annuler_reservation(self):
        self.client.force_login(self.user_a)
        trajet = Trajet.objects.get(conducteur="Bamba Awa")
        res = Reservation.objects.create(
            trajet=trajet,
            passager="Etudiant 1",
            telephone="0712345678",
            places=1,
            utilisateur=self.user_a,
        )
        get_confirm = self.client.get(
            reverse('trajets:annuler_reservation', kwargs={'pk': res.pk})
        )
        self.assertEqual(get_confirm.status_code, 200)

        post_confirm = self.client.post(
            reverse('trajets:annuler_reservation', kwargs={'pk': res.pk})
        )
        self.assertRedirects(post_confirm, trajet.get_absolute_url())
        self.assertFalse(Reservation.objects.filter(pk=res.pk).exists())

    def test_bonus_authentification_niveaux_1_2_3(self):
        # Non connecté sur Proposer -> redirection connexion avec ?next=
        url_nouveau = reverse('trajets:nouveau')
        r_anon = self.client.get(url_nouveau)
        self.assertRedirects(r_anon, f"{reverse('login')}?next={url_nouveau}")

        # Inscription avec mot de passe "1234" -> refusé
        r_weak = self.client.post(
            reverse('inscription'),
            {
                'username': 'nouveau_test',
                'password1': '1234',
                'password2': '1234',
            },
        )
        self.assertEqual(r_weak.status_code, 200)
        self.assertIn('password2', r_weak.context['form'].errors)
        self.assertFalse(User.objects.filter(username='nouveau_test').exists())

        # Inscription valide -> connecté + redirigé vers accueil + menu Bonjour/Déconnexion
        r_signup = self.client.post(
            reverse('inscription'),
            {
                'username': 'nouveau_test',
                'password1': 'SuperMotDePasse2026!',
                'password2': 'SuperMotDePasse2026!',
            },
            follow=True,
        )
        self.assertRedirects(r_signup, reverse('trajets:liste'))
        self.assertContains(r_signup, "Bonjour")
        self.assertContains(r_signup, "nouveau_test")
        self.assertContains(r_signup, "Déconnexion")

        # Déconnexion en POST -> retour Connexion / Inscription
        r_logout = self.client.post(reverse('logout'), follow=True)
        self.assertContains(r_logout, "Connexion")
        self.assertContains(r_logout, "Inscription")

        # Niveau 3 : compte A ne peut pas modifier le trajet du compte B (403)
        yop = Commune.objects.get(nom="Yopougon")
        plateau = Commune.objects.get(nom="Plateau")
        trajet_b = Trajet.objects.create(
            conducteur="Conducteur B",
            telephone="0701020304",
            depart=yop,
            arrivee=plateau,
            date_depart=timezone.now() + timedelta(days=3),
            places=3,
            prix=500,
            proprietaire=self.user_b,
        )
        self.client.force_login(self.user_a)
        r_403 = self.client.get(
            reverse('trajets:modifier', kwargs={'pk': trajet_b.pk})
        )
        self.assertEqual(r_403.status_code, 403)

        # Le lien "Modifier ce trajet" n'est pas affiché au compte A
        r_detail_a = self.client.get(trajet_b.get_absolute_url())
        self.assertNotContains(r_detail_a, "Modifier ce trajet")

        # Le propriétaire B ne peut pas réserver sur son propre trajet
        self.client.force_login(self.user_b)
        r_self = self.client.post(
            trajet_b.get_absolute_url(),
            {'passager': 'Conducteur B', 'telephone': '0701020304', 'places': 1},
        )
        self.assertEqual(r_self.status_code, 200)
        self.assertContains(
            r_self, "Vous ne pouvez pas réserver une place sur votre propre trajet."
        )

        # Page Mon espace accessible pour B avec son trajet
        r_espace = self.client.get(reverse('trajets:mon_espace'))
        self.assertEqual(r_espace.status_code, 200)
        self.assertIn(trajet_b, r_espace.context['mes_trajets'])
