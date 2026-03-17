import os
import sys
from datetime import datetime

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import Base, SessionLocal, engine
from app.models.blog import BlogPost
from app.models.project import Project
from app.models.testimonial import Testimonial
from app.models.suggestion import Suggestion


def seed_database() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # ─── SEED PROJECTS ─────────────────────────────
        if db.query(Project).count() == 0:
            projects = [
                Project(
                    title="Universal Translator Agent",
                    description="AI-powered translation tool built at SMIT. Translates between multiple languages using AI agents.",
                    tech_stack=["Python", "Streamlit", "AI Agents", "LangChain"],
                    category="AI/ML",
                    featured=True,
                    live_url="https://universal-translator-summar.streamlit.app/",
                    github_url="https://github.com/SummarRajpoot/universal-translator-agent",
                    thumbnail_gradient="from-blue-600 to-cyan-600",
                    stats_users="Active",
                    stats_rating="5.0",
                    stats_duration="SMIT Project",
                    order_index=1,
                    published=True
                ),
                Project(
                    title="AI Job Alert Agent",
                    description="Automated job search agent that fetches international jobs, matches with CV using AI and sends alerts via Email and WhatsApp.",
                    tech_stack=["Python", "Flask", "Twilio", "Gmail API", "RemoteOK API"],
                    category="AI/ML",
                    featured=True,
                    live_url=None,
                    github_url="https://github.com/SummarRajpoot/job-alert-agent",
                    thumbnail_gradient="from-purple-600 to-pink-600",
                    stats_users="Personal Use",
                    stats_rating="5.0",
                    stats_duration="SMIT Project",
                    order_index=2,
                    published=True
                ),
            ]
            db.add_all(projects)
            print("Real projects seeded")

        # Blog posts, testimonials, and suggestions seeding blocks are removed as requested.

        db.commit()
        print("Database seeded with real data successfully!")
    except Exception as exc:
        print(f"Seeding error: {exc}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
