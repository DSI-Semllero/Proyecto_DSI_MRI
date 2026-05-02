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

  const consecutiveErrors = useRef(0);
  const inflightRef = useRef(false);

  // Refs para romper la dependencia circular entre restartWizard ↔ _callBackend ↔ _applyResponse
  const callBackendRef = useRef(null);
  const restartWizardRef = useRef(null);

  const restartWizard = useCallback(() => {
    if (inflightRef.current) return;
    consecutiveErrors.current = 0;
    setResolvedParams(EMPTY_PARAMS);
    setCurrentOptions([]);
    setHasPendingQuestion(false);
    setWizardComplete(false);
    setMessages((prev) => {
      callBackendRef.current?.(prev, EMPTY_PARAMS);
      return prev;
    });
  }, []);

  restartWizardRef.current = restartWizard;

  const _applyResponse = useCallback((data) => {
    consecutiveErrors.current = 0;

    if (data.volume_id) {
      const p = data.resolved_params;
      setActiveClass(p.class);
      setModality(p.modality);
      setNoise(p.noise);
      setRf(p.rf);
      setSelectedId(data.volume_id);
      setWizardComplete(true);
      setHasPendingQuestion(false);
      setMessages((prev) => [...prev, { role: "assistant", content: data.message }]);
      setCurrentOptions([]);
      setResolvedParams({ ...EMPTY_PARAMS, ...(data.resolved_params || {}) });
      setTimeout(() => {
        setMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            content: "¿Qué quieres hacer ahora? Puedes preguntarme algo sobre este volumen o explorar otra imagen.",
            options: ["Ver otro volumen"],
          },
        ]);
      }, 800);
    } else if (data.restart_wizard) {
      setMessages((prev) => [...prev, { role: "assistant", content: data.message }]);
      setCurrentOptions([]);
      setResolvedParams({ ...EMPTY_PARAMS, ...(data.resolved_params || {}) });
      restartWizardRef.current?.();
    } else {
      const msgOptions = wizardComplete ? ["Ver otro volumen"] : (data.options || []);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: data.message, options: msgOptions.length > 0 ? msgOptions : undefined },
      ]);
      setCurrentOptions(wizardComplete ? [] : (data.options || []));
      setResolvedParams({ ...EMPTY_PARAMS, ...(data.resolved_params || {}) });
      setHasPendingQuestion(true);
    }
  }, [wizardComplete, setActiveClass, setModality, setNoise, setRf, setSelectedId]);

  const _callBackend = useCallback(async (newMessages, currentParams) => {
    if (inflightRef.current) return;
    if (consecutiveErrors.current >= MAX_CONSECUTIVE_ERRORS) return;

    inflightRef.current = true;
    setIsLoading(true);

    const effectiveVolumeId = wizardComplete ? selectedId : null;
    const effectiveParams = wizardComplete && selectedId
      ? { class: activeClass || null, modality: modality || null, noise: noise || null, rf: rf || null }
      : currentParams;

    try {
      const resp = await fetch(`${API}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: newMessages, resolved_params: effectiveParams, volume_id: effectiveVolumeId }),
      });
      const data = await resp.json();
      if (!resp.ok) {
        consecutiveErrors.current += 1;
        const tooManyErrors = consecutiveErrors.current >= MAX_CONSECUTIVE_ERRORS;
        setMessages((prev) => [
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
      setMessages((prev) => [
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
  }, [_applyResponse, wizardComplete, selectedId, activeClass, modality, noise, rf]);

  callBackendRef.current = _callBackend;

  const open = useCallback(() => {
    setIsOpen(true);
    if (messages.length === 0 && !inflightRef.current) {
      _callBackend([], EMPTY_PARAMS);
    }
  }, [messages.length, _callBackend]);

  const close = useCallback(() => {
    setIsOpen(false);
    setHasPendingQuestion(false);
  }, []);

  const sendMessage = useCallback((text) => {
    if (!text.trim() || isLoading || inflightRef.current) return;
    if (consecutiveErrors.current >= MAX_CONSECUTIVE_ERRORS) {
      consecutiveErrors.current = 0;
    }
    const userMsg = { role: "user", content: text.trim() };
    const newMessages = [...messages, userMsg];
    setMessages(newMessages);
    setCurrentOptions([]);
    _callBackend(newMessages, resolvedParams);
  }, [messages, resolvedParams, isLoading, _callBackend]);

  const selectOption = useCallback((option) => {
    if (isLoading || inflightRef.current) return;
    if (option === "Ver otro volumen") {
      restartWizard();
      return;
    }
    sendMessage(option);
  }, [isLoading, sendMessage, restartWizard]);

  const reset = useCallback(() => {
    if (inflightRef.current) return;
    consecutiveErrors.current = 0;
    setMessages([]);
    setResolvedParams(EMPTY_PARAMS);
    setCurrentOptions([]);
    setHasPendingQuestion(false);
    setWizardComplete(false);
    _callBackend([], EMPTY_PARAMS);
  }, [_callBackend]);

  return {
    isOpen, hasPendingQuestion,
    messages, currentOptions, isLoading, resolvedParams,
    open, close, sendMessage, selectOption, reset, restartWizard,
  };
}
