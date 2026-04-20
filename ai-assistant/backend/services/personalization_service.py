from backend.models.schemas import PersonalizationProfile


def load_user_profile(user_id: str) -> PersonalizationProfile:
    # Placeholder: in real app load from DB
    return PersonalizationProfile(user_id=user_id)


def preference_from_profile(profile: PersonalizationProfile) -> str:
    if profile.prefers_low_emission:
        return "eco"
    return "balanced"


