import { useState, useCallback, useRef } from "react";

const API = "/api";

const EMPTY_PARAMS = { class: null, modality: null, noise: null, rf: null };
const MAX_CONSECUTIVE_ERRORS = 7;

export function useChatStore({ setActiveClass, setModality, setNoise, setRf, setSelectedId, selectedId, activeClass, modality, noise, rf }) {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [resolvedParams, setResolvedParams] = useState(EMPTY_PARAMS);
  const [currentOptions, setCurrentOptions] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [hasPendingQuestion, setHasPendingQuestion] = useState(false);
  const [wizardComplete, setWizardComplete] = useState(false);
  const [chatMode, setChatMode] = useState("routing");

  const consecutiveErrors = useRef(0);
  const inflightRef = useRef(false);
  const messagesRef = useRef([]);
  const wizardCompleteRef = useRef(false);
  const followUpSentRef = useRef(false);
  const chatModeRef = useRef("routing");
  const selectedIdRef = useRef(selectedId);

  // Mantener selectedIdRef actualizado sin necesitar dependencia en callbacks
  selectedIdRef.current = selectedId;

  // Refs para romper dependencias circulares entre callbacks
  const callBackendRef = useRef(null);
  const goToRoutingRef = useRef(null);

  const _setMessages = useCallback((updater) => {
    setMessages((prev) => {
      const next = typeof updater === "function" ? updater(prev) : updater;
      messagesRef.current = next;
      return next;
    });
  }, []);

  const _setWizardComplete = useCallback((val) => {
    wizardCompleteRef.current = val;
    setWizardComplete(val);
  }, []);

  const _setChatMode = useCallback((val) => {
    chatModeRef.current = val;
    setChatMode(val);
  }, []);

  // ── goToRouting: vuelve al paso de routing (mensaje sintético, sin backend) ──
  const goToRouting = useCallback(() => {
    if (inflightRef.current) return;
    consecutiveErrors.current = 0;
    followUpSentRef.current = false;
    setResolvedParams(EMPTY_PARAMS);
    setHasPendingQuestion(false);
    _setWizardComplete(false);
    _setChatMode("routing");

    const opts = ["Buscar imagen", "Pregunta Suelta"];
    if (selectedIdRef.current) opts.push("Pregunta sobre imagen actualmente cargada");

    _setMessages([{
      role: "assistant",
      content: "¿Qué quieres hacer?",
      options: opts,
    }]);
    setCurrentOptions(opts);
  }, [_setWizardComplete, _setChatMode, _setMessages]);

  goToRoutingRef.current = goToRouting;

  // ── _startWizard: arranca el wizard limpio desde el routing ──
  const _startWizard = useCallback(() => {
    consecutiveErrors.current = 0;
    followUpSentRef.current = false;
    _setChatMode("wizard");
    _setWizardComplete(false);
    setResolvedParams(EMPTY_PARAMS);
    setCurrentOptions([]);
    _setMessages([]);
    callBackendRef.current?.([], EMPTY_PARAMS);
  }, [_setChatMode, _setWizardComplete, _setMessages]);

  const _applyResponse = useCallback((data) => {
    consecutiveErrors.current = 0;

    if (data.volume_id) {
      const p = data.resolved_params;
      setActiveClass(p.class);
      setModality(p.modality);
      setNoise(p.noise);
      setRf(p.rf);
      setSelectedId(data.volume_id);
      _setWizardComplete(true);
      _setChatMode("volume_qa");
      followUpSentRef.current = false;
      setHasPendingQuestion(false);
      _setMessages((prev) => [...prev, { role: "assistant", content: data.message }]);
      setCurrentOptions([]);
      setResolvedParams({ ...EMPTY_PARAMS, ...(data.resolved_params || {}) });
      setTimeout(() => {
        if (followUpSentRef.current) return;
        followUpSentRef.current = true;
        _setMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            content: "¿Qué quieres hacer ahora? Puedes preguntarme algo sobre este volumen o explorar otra imagen.",
            options: ["Ver otro volumen"],
          },
        ]);
      }, 800);
    } else if (data.restart_wizard) {
      _setMessages((prev) => [...prev, { role: "assistant", content: data.message }]);
      setCurrentOptions([]);
      setResolvedParams({ ...EMPTY_PARAMS, ...(data.resolved_params || {}) });
      goToRoutingRef.current?.();
    } else {
      const mode = chatModeRef.current;
      const isWizardDone = wizardCompleteRef.current;

      let msgOptions;
      if (mode === "general_qa") {
        msgOptions = ["Volver al inicio"];
      } else if (isWizardDone) {
        msgOptions = ["Ver otro volumen"];
      } else {
        msgOptions = data.options || [];
      }

      _setMessages((prev) => {
        const next = [...prev];
        if (mode === "wizard" && data.aside_message) {
          next.push({ role: "assistant", content: data.aside_message });
        }
        next.push({
          role: "assistant",
          content: data.message,
          options: msgOptions.length > 0 ? msgOptions : undefined,
        });
        return next;
      });
      setCurrentOptions(mode === "general_qa" ? [] : (isWizardDone ? [] : (data.options || [])));
      setResolvedParams({ ...EMPTY_PARAMS, ...(data.resolved_params || {}) });
      setHasPendingQuestion(true);
    }
  }, [_setMessages, _setWizardComplete, _setChatMode, setActiveClass, setModality, setNoise, setRf, setSelectedId]);

  const _callBackend = useCallback(async (newMessages, currentParams) => {
    if (inflightRef.current) return;
    if (consecutiveErrors.current >= MAX_CONSECUTIVE_ERRORS) return;

    inflightRef.current = true;
    setIsLoading(true);

    const mode = chatModeRef.current;
    const isWizardDone = wizardCompleteRef.current;
    const effectiveVolumeId = (mode === "volume_qa" && isWizardDone) ? selectedId : null;
    // En general_qa, selectedId se pasa solo como contexto (no como destino de routing)
    const contextVolumeId = mode === "general_qa" ? (selectedId || null) : effectiveVolumeId;
    const effectiveParams = effectiveVolumeId
      ? { class: activeClass || null, modality: modality || null, noise: noise || null, rf: rf || null }
      : currentParams;

    const body = {
      messages: newMessages,
      resolved_params: effectiveParams,
      ...(contextVolumeId && { volume_id: contextVolumeId }),
      ...(mode === "general_qa" && { mode: "general_qa" }),
    };

    try {
      const resp = await fetch(`${API}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await resp.json();
      if (!resp.ok) {
        consecutiveErrors.current += 1;
        const tooManyErrors = consecutiveErrors.current >= MAX_CONSECUTIVE_ERRORS;
        _setMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            content: tooManyErrors
              ? "El asistente no está disponible en este momento. Intenta de nuevo más tarde."
              : (data.message || "Error al conectar con el asistente."),
          },
        ]);
        setCurrentOptions([]);
      } else {
        _applyResponse(data);
      }
    } catch {
      consecutiveErrors.current += 1;
      const tooManyErrors = consecutiveErrors.current >= MAX_CONSECUTIVE_ERRORS;
      _setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: tooManyErrors
            ? "El asistente no está disponible en este momento. Intenta de nuevo más tarde."
            : "No pude conectar con el asistente. Intenta de nuevo.",
        },
      ]);
      setCurrentOptions([]);
    } finally {
      inflightRef.current = false;
      setIsLoading(false);
    }
  }, [_applyResponse, _setMessages, selectedId, activeClass, modality, noise, rf]);

  callBackendRef.current = _callBackend;

  const open = useCallback(() => {
    setIsOpen(true);
    goToRoutingRef.current?.();
  }, []);

  const close = useCallback(() => {
    setIsOpen(false);
    setHasPendingQuestion(false);
  }, []);

  const sendMessage = useCallback((text) => {
    if (!text.trim() || isLoading || inflightRef.current) return;
    // Routing: usuario escribe pregunta abierta sin elegir opción → auto-modo general_qa
    if (chatModeRef.current === "routing") {
      _setChatMode("general_qa");
      followUpSentRef.current = false;
      consecutiveErrors.current = 0;
      const userMsg = { role: "user", content: text.trim() };
      const newMessages = [...messagesRef.current, userMsg];
      _setMessages(newMessages);
      setCurrentOptions([]);
      _callBackend(newMessages, resolvedParams);
      return;
    }
    if (consecutiveErrors.current >= MAX_CONSECUTIVE_ERRORS) {
      consecutiveErrors.current = 0;
    }
    const userMsg = { role: "user", content: text.trim() };
    const newMessages = [...messagesRef.current, userMsg];
    _setMessages(newMessages);
    setCurrentOptions([]);
    _callBackend(newMessages, resolvedParams);
  }, [resolvedParams, isLoading, _callBackend, _setMessages, _setChatMode]);

  const selectOption = useCallback((option) => {
    if (isLoading || inflightRef.current) return;

    // ── Paso de routing: despacha al modo elegido ──
    if (chatModeRef.current === "routing") {
      if (option === "Buscar imagen") {
        _startWizard();
      } else if (option === "Pregunta Suelta") {
        _setChatMode("general_qa");
        setCurrentOptions([]);
        _setMessages((prev) => [
          ...prev,
          { role: "user", content: option },
          {
            role: "assistant",
            content: "Adelante, ¿sobre qué aspecto de la resonancia magnética quieres saber?",
          },
        ]);
      } else if (option === "Pregunta sobre imagen actualmente cargada") {
        _setChatMode("volume_qa");
        _setWizardComplete(true);
        setCurrentOptions([]);
        _setMessages((prev) => [
          ...prev,
          { role: "user", content: option },
          {
            role: "assistant",
            content: "Claro, ¿qué quieres saber sobre el volumen cargado?",
          },
        ]);
      }
      return;
    }

    // ── Salida hacia routing desde cualquier modo ──
    if (option === "Ver otro volumen" || option === "Volver al inicio") {
      goToRoutingRef.current?.();
      return;
    }

    sendMessage(option);
  }, [isLoading, sendMessage, _startWizard, _setChatMode, _setWizardComplete, _setMessages]);

  const reset = useCallback(() => {
    if (inflightRef.current) return;
    goToRoutingRef.current?.();
  }, []);

  return {
    isOpen, hasPendingQuestion,
    messages, currentOptions, isLoading, resolvedParams,
    open, close, sendMessage, selectOption, reset,
  };
}
