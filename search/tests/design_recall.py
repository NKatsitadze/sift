"""The same missed-job test for designers, with invented posts."""
from datetime import timedelta

from recall import example

from job_radar.models import Job
from job_radar.profile import Profile
from job_radar.rules import remove_reason

DESIGNER = Profile(role="designer", level="senior", years=5, skills=("Figma", "Prototyping", "Design systems"), languages=("English", "Georgian"),
                   work_modes=("remote", "hybrid"), city="Tbilisi", wishes="UI/UX and product design. No graphic or motion design.")


def design_labels() -> list[dict]:
    return [example(*row) for row in [
        ("good", "tune", "Senior Product Designer", "Worldwide", "Figma, design systems and prototypes. Remote."),
        ("good", "test", "UI/UX Designer", "Remote (Europe, Georgia)", "Design web apps in Figma. Remote."),
        ("ok", "test", "UX Researcher", "Worldwide", "Plan and run interviews. Remote."),
        ("no", "tune", "Motion Designer", "Worldwide", "Animated ads in After Effects. Remote."),
    ]]


def design_why(job: Job) -> str:
    """The rules' answer on the day the job was posted."""
    return remove_reason(job, job.posted + timedelta(hours=12), person=DESIGNER)
