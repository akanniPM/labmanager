from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from datetime import date, timedelta
from .models import Reagent, TestLog

class LaboratoryModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="analyst", password="testpassword")

    def test_reagent_expiry_check(self):
        """Test is_expired property logic on Reagent model."""
        expired_reagent = Reagent.objects.create(
            name="Silver Nitrate",
            quantity=100.0,
            expiry_date=date.today() - timedelta(days=5),
            safety_hazard="toxic"
        )
        active_reagent = Reagent.objects.create(
            name="Sodium Chloride",
            quantity=500.0,
            expiry_date=date.today() + timedelta(days=100),
            safety_hazard="none"
        )
        self.assertTrue(expired_reagent.is_expired)
        self.assertFalse(active_reagent.is_expired)

    def test_test_log_within_specs(self):
        """Test is_within_spec compliance validation logic."""
        test_in_spec = TestLog.objects.create(
            sample_name="Ethanol QC",
            sample_id="SMP-TEST-01",
            test_type="chromatography",
            analyst=self.user,
            result_value=99.8,
            ref_min=99.5,
            ref_max=100.0
        )
        test_below_spec = TestLog.objects.create(
            sample_name="Ethanol Low Purity",
            sample_id="SMP-TEST-02",
            test_type="chromatography",
            analyst=self.user,
            result_value=99.2,
            ref_min=99.5,
            ref_max=100.0
        )
        self.assertTrue(test_in_spec.is_within_spec)
        self.assertFalse(test_below_spec.is_within_spec)


class LaboratoryViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="analyst", password="testpassword")
        self.manager = User.objects.create_superuser(username="manager", password="adminpassword")
        
        # Seed a test log
        self.test_log = TestLog.objects.create(
            sample_name="Titration Water",
            sample_id="SMP-TEST-03",
            test_type="titration",
            analyst=self.user,
            result_value=7.0,
            ref_min=6.5,
            ref_max=7.5
        )

    def test_dashboard_redirects_unauthenticated(self):
        """Verify unauthenticated users get redirected to the login page."""
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

    def test_dashboard_authenticated(self):
        """Verify logged-in users get a 200 OK on the dashboard."""
        self.client.login(username="analyst", password="testpassword")
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)

    def test_pdf_export_coa(self):
        """Verify the Certificate of Analysis PDF download serves a PDF file."""
        self.client.login(username="analyst", password="testpassword")
        response = self.client.get(reverse('export_coa_pdf', args=[self.test_log.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertTrue(response.has_header('Content-Disposition'))
        self.assertIn('attachment', response['Content-Disposition'])
