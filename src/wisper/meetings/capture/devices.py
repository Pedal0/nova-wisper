def devices() -> tuple[list[dict], list[dict]]:
    import pyaudiowpatch as pa
    with pa.PyAudio() as audio:
        host = audio.get_host_api_info_by_type(pa.paWASAPI)
        entries = [d for d in audio.get_device_info_generator() if d["hostApi"] == host["index"]]
        return ([d for d in entries if d["maxInputChannels"] and not d["isLoopbackDevice"]],
                [d for d in entries if d["maxOutputChannels"]])
