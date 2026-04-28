"""
Seed the database with sample HCPs, Products, and Interactions.
Run: python seed.py
"""

from database import engine, SessionLocal, Base
from models import HCP, Product, Interaction


def seed():
    """Drop all and recreate tables, then seed with sample data."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    # --- Seed HCPs ---
    hcps = [
        HCP(
            name="Dr. Priya Sharma",
            specialty="Cardiology",
            institution="Apollo Hospitals, Mumbai",
            email="priya.sharma@apollo.com",
            phone="+91-9876543210",
            territory="Mumbai West",
            tier="Tier 1"
        ),
        HCP(
            name="Dr. Rajesh Mehta",
            specialty="Oncology",
            institution="Tata Memorial Hospital",
            email="rajesh.mehta@tmc.com",
            phone="+91-9876543211",
            territory="Mumbai Central",
            tier="Tier 1"
        ),
        HCP(
            name="Dr. Anita Desai",
            specialty="Endocrinology",
            institution="Fortis Healthcare, Bangalore",
            email="anita.desai@fortis.com",
            phone="+91-9876543212",
            territory="Bangalore South",
            tier="Tier 2"
        ),
        HCP(
            name="Dr. Vikram Patel",
            specialty="Neurology",
            institution="NIMHANS, Bangalore",
            email="vikram.patel@nimhans.com",
            phone="+91-9876543213",
            territory="Bangalore North",
            tier="Tier 1"
        ),
        HCP(
            name="Dr. Sunita Reddy",
            specialty="Pulmonology",
            institution="Max Super Speciality, Delhi",
            email="sunita.reddy@max.com",
            phone="+91-9876543214",
            territory="Delhi NCR",
            tier="Tier 2"
        ),
        HCP(
            name="Dr. Arjun Nair",
            specialty="Dermatology",
            institution="Amrita Hospital, Kochi",
            email="arjun.nair@amrita.com",
            phone="+91-9876543215",
            territory="Kerala",
            tier="Tier 3"
        ),
        HCP(
            name="Dr. Kavita Singh",
            specialty="Gastroenterology",
            institution="Medanta, Gurugram",
            email="kavita.singh@medanta.com",
            phone="+91-9876543216",
            territory="Delhi NCR",
            tier="Tier 1"
        ),
        HCP(
            name="Dr. Rahul Gupta",
            specialty="Orthopedics",
            institution="AIIMS, Delhi",
            email="rahul.gupta@aiims.com",
            phone="+91-9876543217",
            territory="Delhi Central",
            tier="Tier 1"
        ),
    ]

    # --- Seed Products ---
    products = [
        Product(name="CardioMax 50mg", category="Cardiovascular", description="ACE inhibitor for hypertension management"),
        Product(name="OncoShield 200mg", category="Oncology", description="Targeted therapy for non-small cell lung cancer"),
        Product(name="NeuroCalm 25mg", category="Neurology", description="Anticonvulsant for epilepsy management"),
        Product(name="GlucoBalance 500mg", category="Endocrinology", description="Metformin-based diabetes management drug"),
        Product(name="PulmoEase Inhaler", category="Pulmonology", description="Bronchodilator for COPD and asthma"),
        Product(name="DermaGlow Cream", category="Dermatology", description="Topical corticosteroid for eczema"),
        Product(name="GastroRelief 40mg", category="Gastroenterology", description="Proton pump inhibitor for GERD"),
        Product(name="BoneStrong 70mg", category="Orthopedics", description="Bisphosphonate for osteoporosis prevention"),
    ]

    # --- Seed Sample Interactions ---
    interactions = [
        Interaction(
            hcp_id=1,
            interaction_type="Meeting",
            date="2025-04-15",
            time="10:30",
            attendees="Dr. Priya Sharma, Regional Manager Amit",
            topics_discussed="Discussed CardioMax 50mg efficacy in elderly patients. Dr. Sharma showed interest in new clinical trial data.",
            materials_shared="CardioMax Clinical Brochure, Phase III Trial Results",
            samples_distributed="CardioMax 50mg x 10 packs",
            sentiment="Positive",
            outcomes="Dr. Sharma agreed to prescribe CardioMax for her next 20 hypertension patients as a trial.",
            follow_up_actions="Send Phase III trial publication by email. Schedule follow-up in 2 weeks.",
            ai_summary="Productive meeting with Dr. Sharma discussing CardioMax efficacy. Strong interest in clinical data, agreed to trial prescriptions.",
            ai_suggested_followups='["Schedule follow-up meeting in 2 weeks", "Send clinical trial Phase III publication", "Add Dr. Sharma to advisory board invite list"]'
        ),
        Interaction(
            hcp_id=2,
            interaction_type="Phone Call",
            date="2025-04-18",
            time="14:00",
            attendees="Dr. Rajesh Mehta",
            topics_discussed="Quick check-in on OncoShield patient outcomes. Discussed upcoming oncology conference.",
            materials_shared="OncoShield Patient Outcome Summary",
            samples_distributed="",
            sentiment="Neutral",
            outcomes="Dr. Mehta wants more data on combination therapy with immunotherapy.",
            follow_up_actions="Prepare combination therapy data packet. Register Dr. Mehta for oncology webinar.",
            ai_summary="Brief phone call with Dr. Mehta about OncoShield. Needs more data on combination therapy approach.",
            ai_suggested_followups='["Prepare combination therapy research data", "Register for oncology webinar", "Schedule in-person meeting next month"]'
        ),
    ]

    db.add_all(hcps)
    db.add_all(products)
    db.add_all(interactions)
    db.commit()
    db.close()

    print("[OK] Database seeded successfully!")
    print(f"   - {len(hcps)} HCPs")
    print(f"   - {len(products)} Products")
    print(f"   - {len(interactions)} Interactions")


if __name__ == "__main__":
    seed()
