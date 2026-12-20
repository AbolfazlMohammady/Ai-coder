from app.config import Settings


def test_model_config_defaults_to_local_inference():
    config = Settings(_env_file=None)
    assert config.llm_base_url == "http://llama-cpp:8080/v1"
    assert config.llm_api_key == "local-inference"
    assert config.inference_backend == "llama.cpp"
