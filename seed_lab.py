import os
import django
from datetime import date, timedelta

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'labmanager.settings')
django.setup()

from django.contrib.auth.models import User
from lab.models import Reagent, TestLog

def seed_database():
    print("Starting database seeding...")
    
    # 1. Create Users
    if not User.objects.filter(username="manager").exists():
        manager = User.objects.create_superuser(
            username="manager",
            email="manager@lab.com",
            password="adminpass",
            first_name="Taiwo",
            last_name="Adejumo"
        )
        print("Superuser 'manager' (password: adminpass) created.")
    else:
        manager = User.objects.get(username="manager")

    if not User.objects.filter(username="analyst").exists():
        analyst = User.objects.create_user(
            username="analyst",
            email="analyst@lab.com",
            password="analystpass",
            first_name="Femi",
            last_name="Balogun"
        )
        print("Analyst user 'analyst' (password: analystpass) created.")
    else:
        analyst = User.objects.get(username="analyst")

    # Clear existing seed data to allow clean re-runs
    Reagent.objects.all().delete()
    TestLog.objects.all().delete()

    # 2. Add Reagents
    reagents_data = [
        {
            "name": "Hydrochloric Acid (HCl)",
            "cas_number": "7647-01-0",
            "grade": "AR",
            "quantity": 500.00,
            "unit": "mL",
            "expiry_date": date.today() + timedelta(days=500),
            "safety_hazard": "corrosive"
        },
        {
            "name": "Sodium Hydroxide (NaOH)",
            "cas_number": "1310-73-2",
            "grade": "AR",
            "quantity": 250.00,
            "unit": "g",
            "expiry_date": date.today() + timedelta(days=320),
            "safety_hazard": "corrosive"
        },
        {
            "name": "Methanol (CH3OH)",
            "cas_number": "67-56-1",
            "grade": "CP",
            "quantity": 2.50,
            "unit": "L",
            "expiry_date": date.today() + timedelta(days=600),
            "safety_hazard": "flammable"
        },
        {
            "name": "Silver Nitrate (AgNO3)",
            "cas_number": "7761-88-8",
            "grade": "AR",
            "quantity": 15.00,
            "unit": "g",  # Low stock test alert
            "expiry_date": date.today() - timedelta(days=20),  # Expired reagent
            "safety_hazard": "toxic"
        },
        {
            "name": "Sodium Chloride (NaCl)",
            "cas_number": "7647-14-5",
            "grade": "TECH",
            "quantity": 25.00,
            "unit": "kg",
            "expiry_date": date.today() + timedelta(days=1000),
            "safety_hazard": "none"
        }
    ]

    for item in reagents_data:
        r = Reagent.objects.create(**item)
        print(f"Created Reagent: {r.name}")

    # 3. Add Test Logs
    test_logs_data = [
        {
            "sample_name": "Ethanol Production Batch 14",
            "sample_id": "SMP-2026-0001",
            "test_type": "chromatography",
            "analyst": analyst,
            "parameters": {
                "column": "C18 Hypersil",
                "mobile_phase": "Water:Methanol (10:90)",
                "injection_volume_ul": 10,
                "retention_time_min": 4.52
            },
            "result_value": 99.850,
            "result_unit": "%",
            "status": "approved",
            "ref_min": 99.500,
            "ref_max": 100.000,
            "notes": "HPLC analysis indicates high purity ethanol batch. Suitable for packaging."
        },
        {
            "sample_name": "Waste Water Treatment Tank B",
            "sample_id": "SMP-2026-0002",
            "test_type": "ph",
            "analyst": analyst,
            "parameters": {
                "temperature_c": 24.5,
                "conductivity_us": 1240,
                "calibration_buffer": "4.00, 7.00"
            },
            "result_value": 5.820,
            "result_unit": "pH",
            "status": "flagged",  # Out of spec (below ref_min 6.50)
            "ref_min": 6.500,
            "ref_max": 8.500,
            "notes": "pH level is too acidic. Neutralization with lime/NaOH slurry is required before effluent discharge."
        },
        {
            "sample_name": "Caustic Soda Storage Tank 4",
            "sample_id": "SMP-2026-0003",
            "test_type": "titration",
            "analyst": analyst,
            "parameters": {
                "sample_weight_g": 2.150,
                "titrant_volume_ml": 22.45,
                "normality_hcl": 0.501,
                "indicator": "Methyl Orange"
            },
            "result_value": 48.200,
            "result_unit": "%",
            "status": "pending",
            "ref_min": 45.000,
            "ref_max": 50.000,
            "notes": "Acid-Base titration performed to determine alkaline strength."
        },
        {
            "sample_name": "Ultra-Pure Boiler Feedwater",
            "sample_id": "SMP-2026-0004",
            "test_type": "ph",
            "analyst": analyst,
            "parameters": {
                "temperature_c": 25.0,
                "conductivity_us": 1.2,
                "calibration_buffer": "7.00, 10.00"
            },
            "result_value": 7.210,
            "result_unit": "pH",
            "status": "approved",
            "ref_min": 6.800,
            "ref_max": 7.600,
            "notes": "Boiler feedwater meets specifications. Low conductivity confirms demineralizer operational efficiency."
        },
        {
            "sample_name": "Industrial Vinegar Batch 99",
            "sample_id": "SMP-2026-0005",
            "test_type": "titration",
            "analyst": analyst,
            "parameters": {
                "sample_weight_g": 5.000,
                "titrant_volume_ml": 31.80,
                "normality_naoh": 0.100,
                "indicator": "Phenolphthalein"
            },
            "result_value": 3.820,
            "result_unit": "%",
            "status": "flagged",  # Out of spec (below ref_min 4.00)
            "ref_min": 4.000,
            "ref_max": 6.000,
            "notes": "Acetic acid titration results in concentration slightly below commercial grade specs. Batch requires fortification."
        }
    ]

    for item in test_logs_data:
        t = TestLog.objects.create(**item)
        print(f"Created TestLog: {t.sample_id} - status: {t.status}")

    print("Database seeding completed successfully!")

if __name__ == "__main__":
    seed_database()
