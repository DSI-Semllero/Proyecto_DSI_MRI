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
  const messagesRef = useRef([]);
  const wizardCompleteRef = useRef(false);
  const followUpSentRef = useRef(false);

  // Refs para romper la dependencia circular entre restartWizard ↔ _callBackend ↔ _applyResponse
  const callBackendRef = useRef(null);
  const restartWizardRef = useRef(null);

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

  const restartWizard = useCallback(() => {
    if (inflightRef.current) return;
    consecutiveErrors.current = 0;
    followUpSentRef.current = false;
    setResolvedParams(EMPTY_PARAMS);
    setCurrentOptions([]);
    setHasPendingQuestion(false);
    _setWizardComplete(false);
    _setMessages([]);
    callBackendRef.current?.([], EMPTY_PARAMS);
  }, [_setWizardComplete, _setMessages]);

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
      _setWizardComplete(true);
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
      restartWizardRef.current?.();
    } else {
      const isWizardDone = wizardCompleteRef.current;
      const msgOptions = isWizardDone ? ["Ver otro volumen"] : (data.options || []);
      _setMessages((prev) => [
        ...prev,
        { role: "assistant", content: data.message, options: msgOptions.length > 0 ? msgOptions : undefined },
      ]);
      setCurrentOptions(isWizardDone ? [] : (data.options || []));
      setResolvedParams({ ...EMPTY_PARAMS, ...(data.resolved_params || {}) });
      setHasPendingQuestion(true);
    }
  }, [_setMessages, _setWizardComplete, setActiveClass, setModality, setNoise, setRf, setSelectedId]);

  const _callBackend = useCallback(async (newMessages, currentParams) => {
    if (inflightRef.current) return;
    if (consecutiveErrors.current >= MAX_CONSECUTIVE_ERRORS) return;

    inflightRef.current = true;
    setIsLoading(true);

    const isWizardDone = wizardCompleteRef.current;
    const effectiveVolumeId = isWizardDone ? selectedId : null;
    const effectiveParams = isWizardDone && selectedId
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
    if (messagesRef.current.length === 0 && !inflightRef.current) {
      _callBackend([], EMPTY_PARAMS);
    }
  }, [_callBackend]);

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
    const newMessages = [...messagesRef.current, userMsg];
    _setMessages(newMessages);
    setCurrentOptions([]);
    _callBackend(newMessages, resolvedParams);
  }, [resolvedParams, isLoading, _callBackend, _setMessages]);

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
    followUpSentRef.current = false;
    _setMessages([]);
    setResolvedParams(EMPTY_PARAMS);
    setCurrentOptions([]);
    setHasPendingQuestion(false);
    _setWizardComplete(false);
    _callBackend([], EMPTY_PARAMS);
  }, [_callBackend, _setMessages, _setWizardComplete]);

  return {
    isOpen, hasPendingQuestion,
    messages, currentOptions, isLoading, resolvedParams,
    open, close, sendMessage, selectOption, reset, restartWizard,
  };
}
