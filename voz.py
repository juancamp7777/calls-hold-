"""
Voz: pasar audio a texto y texto a audio.

Claude no procesa audio, así que esta parte usa OpenAI (Whisper y TTS).
Es opcional: sin OPENAI_API_KEY el asistente funciona solo con texto.
"""

import os

MODELO_VOZ_A_TEXTO = os.getenv("MODELO_VOZ_A_TEXTO", "whisper-1")
MODELO_TEXTO_A_VOZ = os.getenv("MODELO_TEXTO_A_VOZ", "gpt-4o-mini-tts")
# VOZ_ASISTENTE (no "VOZ"): evita que una variable vieja en el hosting pise la voz elegida
VOZ = os.getenv("VOZ_ASISTENTE", "marin")
ESTILO_VOZ = os.getenv(
    "ESTILO_VOZ",
    "Eres una mujer paisa de Medellín, de unos 27 años. Voz muy sensual y seductora: suave, melosa, "
    "un poco susurrada y aireada, grave y envolvente, con picardía y una sonrisa coqueta en la voz. "
    "Acento paisa marcado: alarga las vocales, cantadito, con el tono melódico típico de Medellín. "
    "Habla lento y fluido, con respiraciones suaves y pausas, como si hablaras muy cerca del micrófono. "
    "Nada de tono de locutora, nada robótico ni plano.",
)

_cliente = None


def disponible() -> bool:
    return bool(os.getenv("OPENAI_API_KEY"))


def _openai():
    global _cliente
    if _cliente is None:
        from openai import OpenAI

        _cliente = OpenAI(api_key=os.getenv("OPENAI_API_KEY", "").strip().strip('"'))
    return _cliente


def voz_a_texto(ruta_audio: str) -> str:
    with open(ruta_audio, "rb") as f:
        r = _openai().audio.transcriptions.create(model=MODELO_VOZ_A_TEXTO, file=f, language="es")
    return r.text.strip()


def texto_a_voz(texto: str, ruta_salida: str) -> None:
    """Genera un audio OGG/Opus (el formato de las notas de voz de Telegram)."""
    with _openai().audio.speech.with_streaming_response.create(
        model=MODELO_TEXTO_A_VOZ, voice=VOZ, input=texto, instructions=ESTILO_VOZ, response_format="opus"
    ) as r:
        r.stream_to_file(ruta_salida)
