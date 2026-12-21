PARAKEET_DIR = "models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8"
PARAKEET_FILES = ("encoder.int8.onnx", "decoder.int8.onnx", "joiner.int8.onnx", "tokens.txt")
COHERE_MODELS = {
    "nano": ("CohereLabs/cohere-transcribe-2.0-nano", "5c711e69110b7a9759876fe2e1ad4d831ab7bdc8"),
    "2.0": ("CohereLabs/cohere-transcribe-2.0", "48365bd792a8542f8a833ee468c261106a9dc80d"),
}
COHERE_FILES = (
    "config.json", "generation_config.json", "processor_config.json",
    "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json",
    "alignment_tokenizer/tokenizer.json", "alignment_tokenizer/tokenizer_config.json",
    "chat_template.jinja", "model.safetensors",
)
