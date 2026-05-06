from flask import Blueprint, jsonify, request
from services.chat_service import call_llm, call_qa_llm, call_general_qa_llm, HF_API_KEY

chat_bp = Blueprint("chat", __name__)

REQUIRED_PARAM_KEYS = {"class", "modality", "noise", "rf"}


@chat_bp.route("/chat", methods=["POST"])
def chat():
    """
    Recibe el historial de mensajes y los parámetros resueltos hasta el momento.
    Llama al LLM de Mistral y retorna la siguiente pregunta o el volume_id final.

    Request body:
      {
        "messages": [{"role": "user"|"assistant", "content": "..."}],
        "resolved_params": {"class": null, "modality": null, "noise": null, "rf": null}
      }
    """
    if not HF_API_KEY:
        return jsonify({
            "error": "HF_API_KEY no configurada en el servidor.",
            "message": "El asistente no está disponible en este momento.",
        }), 503

    body = request.get_json(silent=True)
    if not body or "resolved_params" not in body:
        return jsonify({"error": "Body inválido. Se requiere 'resolved_params'."}), 400

    resolved_params = body.get("resolved_params", {})
    if not isinstance(resolved_params, dict) or not REQUIRED_PARAM_KEYS.issubset(resolved_params.keys()):
        return jsonify({
            "error": "resolved_params debe contener: class, modality, noise, rf."
        }), 400

    messages = body.get("messages", [])
    if not isinstance(messages, list):
        return jsonify({"error": "'messages' debe ser una lista."}), 400

    volume_id = body.get("volume_id") or None
    mode = body.get("mode") or None

    try:
        if mode == "general_qa":
            # volume_id se usa solo como contexto, no como destino de routing
            result = call_general_qa_llm(messages, volume_id=volume_id)
            result.setdefault("restart_wizard", False)
        elif volume_id:
            result = call_qa_llm(messages, volume_id, resolved_params)
        else:
            result = call_llm(messages, resolved_params)
            result.setdefault("restart_wizard", False)
        return jsonify(result), 200
    except RuntimeError as e:
        return jsonify({
            "error": str(e),
            "message": "No pude conectar con el asistente. Intenta de nuevo.",
        }), 503
