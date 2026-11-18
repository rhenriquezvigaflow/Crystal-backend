from __future__ import annotations

import re


def notification_alarm_name(
    name: str,
    *,
    tag_id: str | None,
    lagoon_id: str,
) -> str:
    """Translate known generated names without changing stored or custom names."""
    number = r"([0-9]+(?:[.,][0-9]+)?)"
    if tag_id:
        tag = re.escape(tag_id)
        fixed_names = (
            (rf"{tag} cambia a falla", f"{tag_id} changes to fault"),
            (rf"Falla en bomba {tag}", f"Pump fault for {tag_id}"),
            (rf"Falla en v[aá]lvula {tag}", f"Valve fault for {tag_id}"),
            (
                rf"P[eé]rdida de comunicaci[oó]n en bomba {tag}",
                f"Communication loss in pump {tag_id}",
            ),
        )
        for pattern, translated in fixed_names:
            if re.fullmatch(pattern, name, flags=re.IGNORECASE):
                return translated
        numbered_names = (
            (rf"{tag} en estado {number}", f"{tag_id} in state ", ""),
            (
                rf"{tag} sin comunicaci[oó]n {number} segundos",
                f"{tag_id} communication loss for ",
                " seconds",
            ),
        )
        for pattern, prefix, suffix in numbered_names:
            match = re.fullmatch(pattern, name, flags=re.IGNORECASE)
            if match:
                return f"{prefix}{match.group(1)}{suffix}"
    match = re.fullmatch(
        rf"Laguna {re.escape(lagoon_id)} sin se[nñ]al {number} horas",
        name,
        flags=re.IGNORECASE,
    )
    if match:
        return f"Lagoon {lagoon_id} signal loss for {match.group(1)} hours"
    return name


def notification_alarm_reason(reason: str) -> str:
    """Translate reason display text while leaving protocol tokens untouched."""
    fixed_reasons = {
        "tipo_alarma_no_soportado": "Unsupported alarm type",
        "tag_ausente": "Tag missing",
        "valor_no_numerico": "Value is not numeric",
        "umbral_sin_limites": "Threshold has no limits",
        "condicion_transicion_invalida": "Invalid transition condition",
        "sin_transicion_reciente": "No recent transition",
        "lista_estados_invalida": "Invalid state list",
        "lista_not_in_invalida": "Invalid excluded state list",
        "condicion_de_estado_no_configurada": "State condition not configured",
        "comm_loss_laguna_observada": "Lagoon signal received",
        "comunicacion_restaurada": "Communication restored",
        "baseline_comunicacion_inicializada": "Communication baseline initialized",
        "baseline_laguna_inicializada": "Lagoon baseline initialized",
    }
    if reason in fixed_reasons:
        return fixed_reasons[reason]
    prefix, separator, details = reason.partition(":")
    prefixes = {
        "umbral_operador": "Threshold rule",
        "umbral_rango": "Threshold range",
        "transicion_estado": "State transition",
        "estado_igual_a": "State equals",
        "estado_en": "State in",
        "estado_no_en": "State not in",
        "comm_loss_edad_seg": "Communication loss age (s)",
        "laguna_sin_senal_edad_seg": "Lagoon signal loss age (s)",
        "laguna_con_senal_edad_seg": "Lagoon signal age (s)",
    }
    if not separator or prefix not in prefixes:
        return reason
    if prefix == "umbral_rango":
        details = details.replace("bajo=", "low=").replace("alto=", "high=")
    elif prefix == "transicion_estado":
        details = details.replace("objetivo=", "target=")
    elif prefix in {
        "comm_loss_edad_seg",
        "laguna_sin_senal_edad_seg",
        "laguna_con_senal_edad_seg",
    }:
        details = details.replace(":timeout_seg:", ":timeout (s):")
    return f"{prefixes[prefix]}: {details}"
