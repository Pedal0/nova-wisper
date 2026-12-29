def model_statuses(root) -> str:
    from wisper.meetings.speaker_models.constants import DIRECTORY, FILES
    from wisper.engines.assets.cohere_dir import cohere_dir
    from wisper.engines.assets.validate_model import validate_model
    statuses = []
    for variant in ("nano", "2.0"):
        try:
            validate_model(root / cohere_dir(variant), "cohere", variant)
            status = "installé"
        except FileNotFoundError:
            status = "à installer"
        statuses.append(f"Cohere {variant} : {status}")
    statuses.append("Voix : " + ("installées" if all((root / DIRECTORY / name).exists() for name in FILES) else "à installer"))
    return ("\n".join(statuses) + "\n\nInstallation explicite depuis le projet :\n"
            "python scripts/download_model.py --model 2.0\npython scripts/download_meeting_models.py")
