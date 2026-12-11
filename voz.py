"""
Voz: pasar audio a texto y texto a audio.

Claude no procesa audio, así que:
  - escuchar (audio -> texto): OpenAI Whisper
  - hablar (texto -> audio): ElevenLabs si hay ELEVENLABS_API_KEY y ELEVENLABS_VOICE_ID
    (voces mucho más humanas); si no, OpenAI.
Es opcional: sin OPENAI_API_KEY el asistente funciona solo con texto.
"""

import os
import re

MODELO_VOZ_A_TEXTO = os.getenv("MODELO_VOZ_A_TEXTO", "whisper-1")
MODELO_TEXTO_A_VOZ = os.getenv("MODELO_TEXTO_A_VOZ", "gpt-4o-mini-tts")
# VOZ_ASISTENTE (no "VOZ"): evita que una variable vieja en el hosting pise la voz elegida
VOZ = os.getenv("VOZ_ASISTENTE", "nova")
ESTILO_VOZ = os.getenv(
    "ESTILO_VOZ",
    "Eres una chica paisa de Medellín de 22 años. Voz muy joven y muy femenina: aguda, dulce y suave, "
    "tierna y coqueta, con una sonrisa en la voz y un tono juguetón y sensual. Nada grave ni madura. "
    "Acento paisa marcado: cantadito, alarga las vocales, melodía típica de Medellín. "
    "Habla fluida y natural, como una chica joven mandando una nota de voz, con respiraciones suaves "
    "y pausas cortas. Nada de tono de locutora, nada robótico ni plano.",
)

# ElevenLabs (opcional). Documentación: POST /v1/text-to-speech/{voice_id}, cabecera xi-api-key
ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "b2htR0pMe28pYwCY9gnP").strip()  # Sofía
ELEVENLABS_MODELO = os.getenv("ELEVENLABS_MODELO", "eleven_multilingual_v2")
# 0-1. Menos estabilidad = más emoción y variación; más "style" = más exagerado/expresivo
EL_STABILITY = float(os.getenv("EL_STABILITY", "0.25"))
EL_SIMILARITY = float(os.getenv("EL_SIMILARITY", "0.8"))
EL_STYLE = float(os.getenv("EL_STYLE", "0.7"))
EL_SPEED = float(os.getenv("EL_SPEED", "1.0"))

_cliente = None


def _clave(nombre: str) -> str:
    return os.getenv(nombre, "").strip().strip('"')


def usa_elevenlabs() -> bool:
    return bool(_clave("ELEVENLABS_API_KEY") and ELEVENLABS_VOICE_ID)


def proveedor() -> str:
    return f"ElevenLabs ({ELEVENLABS_VOICE_ID})" if usa_elevenlabs() else f"OpenAI ({VOZ})"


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


def _limpiar_para_voz(texto: str) -> str:
    """Quita emojis, símbolos y formato para que la voz no se trabe ni cambie de tono."""
    texto = re.sub(r"```.*?```", " ", texto, flags=re.S)
    texto = re.sub(r"[*_`#>•]|—", " ", texto)
    texto = "".join(c for c in texto if c.isalnum() or c.isspace() or c in ".,;:¿?¡!'\"()-%$")
    return re.sub(r"\s+", " ", texto).strip()


def _elevenlabs(texto: str, formato: str) -> bytes:
    import httpx

    r = httpx.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE_ID}",
        params={"output_format": formato},
        headers={"xi-api-key": _clave("ELEVENLABS_API_KEY"), "Content-Type": "application/json"},
        json={
            "text": texto,
            "model_id": ELEVENLABS_MODELO,
            "voice_settings": {
                "stability": EL_STABILITY,
                "similarity_boost": EL_SIMILARITY,
                "style": EL_STYLE,
                "speed": EL_SPEED,
                "use_speaker_boost": True,
            },
        },
        timeout=60,
    )
    if r.status_code != 200:
        raise RuntimeError(f"ElevenLabs {r.status_code}: {r.text[:300]}")
    return r.content


def texto_a_voz(texto: str, ruta_salida: str) -> None:
    texto = _limpiar_para_voz(texto) or "Listo."
    if usa_elevenlabs():
        with open(ruta_salida, "wb") as f:
            f.write(_elevenlabs(texto, "opus_48000_64"))  # Ogg/Opus = nota de voz de Telegram
        return
    """Genera un audio OGG/Opus (el formato de las notas de voz de Telegram)."""
    with _openai().audio.speech.with_streaming_response.create(
        model=MODELO_TEXTO_A_VOZ, voice=VOZ, input=texto, instructions=ESTILO_VOZ, response_format="opus"
    ) as r:
        r.stream_to_file(ruta_salida)
