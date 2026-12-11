"""
Voz: pasar audio a texto y texto a audio.

Claude no procesa audio, así que esta parte usa OpenAI (Whisper y TTS).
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


def _limpiar_para_voz(texto: str) -> str:
    """Quita emojis, símbolos y formato para que la voz no se trabe ni cambie de tono."""
    texto = re.sub(r"```.*?```", " ", texto, flags=re.S)
    texto = re.sub(r"[*_`#>•]|—", " ", texto)
    texto = "".join(c for c in texto if c.isalnum() or c.isspace() or c in ".,;:¿?¡!'\"()-%$")
    return re.sub(r"\s+", " ", texto).strip()


def texto_a_voz(texto: str, ruta_salida: str) -> None:
    texto = _limpiar_para_voz(texto) or "Listo."
    """Genera un audio OGG/Opus (el formato de las notas de voz de Telegram)."""
    with _openai().audio.speech.with_streaming_response.create(
        model=MODELO_TEXTO_A_VOZ, voice=VOZ, input=texto, instructions=ESTILO_VOZ, response_format="opus"
    ) as r:
        r.stream_to_file(ruta_salida)
