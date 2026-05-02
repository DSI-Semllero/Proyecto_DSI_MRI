import { useState, useCallback } from "react";

const API = "/api";

const EMPTY_PARAMS = { class: null, modality: null, noise: null, rf: null };

export function useChatStore({ setActiveClass, setModality, setNoise, setRf, setSelectedId, selectedId, activeClass, modality, noise, rf }) {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [resolvedParams, setResolvedParams] = useState(EMPTY_PARAMS);
  const [currentOptions, setCurrentOptions] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [hasPendingQuestion, setHasPendingQuestion] = useState(false);
  const [wizardComplete, setWizardComplete] = useState(false);

  const _applyResponse = useCallback((data) => {
    setMessages((prev) => [
      ...prev,
      { role: "assistant", content: data.message },
    ]);
    setCurrentOptions(data.options || []);
    setResolvedParams({ ...EMPTY_PARAMS, ...(data.resolved_params || {}) });

    if (data.volume_id) {
      const p = data.resolved_params;
      setActiveClass(p.class);
      setModality(p.modality);
      setNoise(p.noise);
      setRf(p.rf);
      setSelectedId(data.volume_id);
      setWizardComplete(true);
      setHasPendingQuestion(false);
    } else {
      setHasPendingQuestion(true);
    }
  }, [setActiveClass, setModality, setNoise, setRf, setSelectedId]);

  const _callBackend = useCallback(async (newMessages, currentParams) => {
    setIsLoading(true);
    // Solo enviar volume_id (modo Q&A) cuando el wizard se completó vía chat,
    // no cuando hay una imagen cargada manualmente en el visor.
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
        setMessages((prev) => [
          ...prev,
          { role: "assistant", content: data.message || "Error al conectar con el asistente." },
        ]);
        setCurrentOptions([]);
      } else {
        _applyResponse(data);
      }
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "No pude conectar con el asistente. Intenta de nuevo." },
      ]);
      setCurrentOptions([]);
    } finally {
      setIsLoading(false);
    }
  }, [_applyResponse, wizardComplete, selectedId, activeClass, modality, noise, rf]);

  const open = useCallback(() => {
    setIsOpen(true);
    if (messages.length === 0) {
      _callBackend([], EMPTY_PARAMS);
    }
  }, [messages.length, _callBackend]);

  const close = useCallback(() => {
    setIsOpen(false);
    setHasPendingQuestion(false);
  }, []);

  const sendMessage = useCallback((text) => {
    if (!text.trim() || isLoading) return;
    const userMsg = { role: "user", content: text.trim() };
    const newMessages = [...messages, userMsg];
    setMessages(newMessages);
    setCurrentOptions([]);
    _callBackend(newMessages, resolvedParams);
  }, [messages, resolvedParams, isLoading, _callBackend]);

  const selectOption = useCallback((option) => {
    if (isLoading) return;
    sendMessage(option);
  }, [isLoading, sendMessage]);

  const reset = useCallback(() => {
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
    open, close, sendMessage, selectOption, reset,
  };
}
