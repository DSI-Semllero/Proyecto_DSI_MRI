import pytest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from services.chat_service import approximate_params, build_volume_id, VALID_PARAMS

def test_approximate_params_all_valid():
    params = {"class": "normal", "modality": "T2", "noise": "3", "rf": "20"}
    result, approximated, note = approximate_params(params)
    assert result == params
    assert approximated is False
    assert note is None

def test_approximate_noise_out_of_range_high():
    params = {"class": "normal", "modality": "T1", "noise": "15", "rf": "0"}
    result, approximated, note = approximate_params(params)
    assert result["noise"] == "9"
    assert approximated is True
    assert "9" in note

def test_approximate_noise_out_of_range_low():
    params = {"class": "normal", "modality": "T1", "noise": "-1", "rf": "0"}
    result, approximated, note = approximate_params(params)
    assert result["noise"] == "0"
    assert approximated is True

def test_approximate_rf_out_of_range():
    params = {"class": "ms", "modality": "PD", "noise": "5", "rf": "60"}
    result, approximated, note = approximate_params(params)
    assert result["rf"] == "40"
    assert approximated is True

def test_approximate_noise_non_numeric():
    params = {"class": "normal", "modality": "T1", "noise": "abc", "rf": "0"}
    result, approximated, note = approximate_params(params)
    assert result["noise"] == "0"
    assert approximated is True
    assert "abc" in note  # note must reference the original invalid value

def test_approximate_rf_non_numeric():
    params = {"class": "ms", "modality": "T2", "noise": "3", "rf": "mucho"}
    result, approximated, note = approximate_params(params)
    assert result["rf"] == "0"
    assert approximated is True
    assert "mucho" in note

def test_approximate_invalid_class_sets_none_and_approximated():
    params = {"class": "unknown", "modality": "T1", "noise": "0", "rf": "0"}
    result, approximated, note = approximate_params(params)
    assert result["class"] is None
    assert approximated is True
    assert note is not None

def test_approximate_invalid_modality_sets_none_and_approximated():
    params = {"class": "normal", "modality": "FLAIR", "noise": "0", "rf": "0"}
    result, approximated, note = approximate_params(params)
    assert result["modality"] is None
    assert approximated is True
    assert note is not None

def test_build_volume_id():
    params = {"class": "normal", "modality": "T2", "noise": "3", "rf": "20"}
    assert build_volume_id(params) == "normal_t2_pn3_rf20"

def test_build_volume_id_ms():
    params = {"class": "ms", "modality": "PD", "noise": "9", "rf": "40"}
    assert build_volume_id(params) == "ms_pd_pn9_rf40"
