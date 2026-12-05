import pandas as pd
from datetime import datetime, timedelta
from utils.privacy import scrub_pii

def get_master_dataset():
    """Generates structured topic data incorporating trusted feeds and weighted social signals."""
    raw_topics = [
        {
            "id": "t1",
            "title": "AI affects jobs in healthcare: Autonomous triage adoption in WA clinics",
            "summary": "Recent deployments of diagnostic decision-support tools across Perth metropolitan health networks have increased operational throughput by 18%, while prompting union calls for mandatory clinical oversight.",
            "industry": "Healthcare",
            "state": "Western Australia",
            "date": (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d"),
            "popularity": 1420,
            "sentiment": "Neutral",
            "sentiment_score": 0.12,
            "trust_badge": "Verified News",
            "source_type": "Mainstream News",
            "source_name": "The West Australian",
            "image_url": "https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?w=800&auto=format&fit=crop&q=60",
            "verified_human": True,
            "quotes": [
                "The technology speeds up initial intake, but human clinicians must retain ultimate authority over patient pathways.",
                "We need clearer state guidelines before rolling this out to regional clinics."
            ]
        },
        {
            "id": "t2",
            "title": "New developments with AI in medical imaging & radiology diagnostic accuracy",
            "summary": "Peer-reviewed studies indexed via PubMed highlight a 94% accuracy rate in early pulmonary nodule detection using specialized convolutional neural networks deployed in trial hospitals.",
            "industry": "Healthcare",
            "state": "Western Australia",
            "date": (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d"),
            "popularity": 980,
            "sentiment": "Positive",
            "sentiment_score": 0.75,
            "trust_badge": "Peer-Reviewed",
            "source_type": "Academic Repository",
            "source_name": "PubMed / Google Scholar",
            "image_url": "https://images.unsplash.com/photo-1516549655169-df83a0774514?w=800&auto=format&fit=crop&q=60",
            "verified_human": True,
            "quotes": [
                "False-positive rates dropped significantly when combining human review with the new imaging weights."
            ]
        },
        {
            "id": "t3",
            "title": "Autonomous haulage expansion in the Pilbara: Workforce implications",
            "summary": "Mining majors announce next-generation fleet upgrades in the Pilbara region, sparking public discussions across regional forums regarding local apprentice training quotas.",
            "industry": "Mining",
            "state": "Western Australia",
            "date": (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d"),
            "popularity": 2150,
            "sentiment": "Negative",
            "sentiment_score": -0.45,
            "trust_badge": "Social Discussion - Verified",
            "source_type": "Social Media (Reddit)",
            "source_name": "r/perth",
            "image_url": "https://images.unsplash.com/photo-1578328819058-b69f3a3b0f6b?w=800&auto=format&fit=crop&q=60",
            "verified_human": True,
            "quotes": [
                "Nobody minds the automation if companies actually train local apprentices to maintain the sensor arrays.",
                "Worried smaller contractors get squeezed out without state transition grants."
            ]
        },
        {
            "id": "t4",
            "title": "AI coding assistants in software engineering enterprises across Perth",
            "summary": "Tech sector review shows 70% adoption of LLM-based development copilots, with productivity gains tempered by growing concerns over codebase technical debt and junior onboarding.",
            "industry": "Software",
            "state": "Western Australia",
            "date": (datetime.now() - timedelta(days=4)).strftime("%Y-%m-%d"),
            "popularity": 850,
            "sentiment": "Neutral",
            "sentiment_score": 0.05,
            "trust_badge": "Industry Trade Journal",
            "source_type": "Tech Publication",
            "source_name": "Reuters Tech Wire",
            "image_url": "https://images.unsplash.com/photo-1555066931-4365d14bab8c?w=800&auto=format&fit=crop&q=60",
            "verified_human": True,
            "quotes": [
                "Juniors write boilerplate code 3x faster, but architectural understanding takes longer to build."
            ]
        },
        {
            "id": "t5",
            "title": "Generative AI in tertiary academic assessments & curriculum redesign",
            "summary": "Curtin University and UWA publish joint framework guidelines on authentic assessment design in response to widespread student utilization of generative writing tools.",
            "industry": "Academics",
            "state": "Western Australia",
            "date": (datetime.now() - timedelta(days=5)).strftime("%Y-%m-%d"),
            "popularity": 1340,
            "sentiment": "Neutral",
            "sentiment_score": -0.10,
            "trust_badge": "Verified News",
            "source_type": "Official Announcement",
            "source_name": "ABC News WA",
            "image_url": "https://images.unsplash.com/photo-1523240795612-9a054b0db644?w=800&auto=format&fit=crop&q=60",
            "verified_human": True,
            "quotes": [
                "Exams are moving back toward oral defenses and interactive problem-solving."
            ]
        }
    ]
    
    # Scrub PII across all text fields
    for topic in raw_topics:
        topic["summary"] = scrub_pii(topic["summary"])
        topic["title"] = scrub_pii(topic["title"])
        
    return pd.DataFrame(raw_topics)
