def extract_env_from_text(text: str) -> str:
    import config
    for alias, env in config.ENV_ALIASES.items():
        if alias in text:
            return env
    for env in config.ENVIRONMENTS:
        if env in text:
            return env
    return config.DEFAULT_ENV
