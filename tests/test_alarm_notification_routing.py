from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.alarms.models import AlarmDefinition, AlarmNotificationRule
from app.alarms.presentation import notification_alarm_name, notification_alarm_reason
from app.alarms.service import AlarmTransition, _route_notifications


def test_route_notifications_keeps_matching_rule_when_targets_repeat(monkeypatch):
    definition = AlarmDefinition(
        id="definition-1",
        lagoon_id="ava_lagoons",
        tag_id="PT145_R_SCADA",
        code="threshold_pt145_r_scada_min",
        name="PT145 min threshold",
        alarm_type="threshold",
        severity="critical",
        condition={"op": "<", "value": 1.07},
    )
    transition = AlarmTransition(
        transition="OPEN",
        event_id="event-1",
        alarm_definition_id="definition-1",
        alarm_code="threshold_pt145_r_scada_min",
        lagoon_id="ava_lagoons",
        tag_id="PT145_R_SCADA",
        alarm_type="threshold",
        severity="critical",
        happened_at=datetime(2026, 4, 17, 4, 54, 43, tzinfo=timezone.utc),
        value=0.91,
        reason="umbral_operador:<:1.07",
    )

    fit_rule = AlarmNotificationRule(
        id="rule-fit",
        enabled=True,
        scope="global",
        lagoon_id=None,
        alarm_definition_id=None,
        alarm_type="threshold",
        severity="critical",
        tag_pattern="FIT*",
        channel="email",
        target="rhenriquez@vigaflow.com",
    )
    pt_rule = AlarmNotificationRule(
        id="rule-pt",
        enabled=True,
        scope="global",
        lagoon_id=None,
        alarm_definition_id=None,
        alarm_type="threshold",
        severity="critical",
        tag_pattern="PT*",
        channel="email",
        target="rhenriquez@vigaflow.com",
    )

    monkeypatch.setattr(
        "app.alarms.service.AlarmRepository.get_notification_rules",
        lambda **_kwargs: [fit_rule, pt_rule],
    )
    monkeypatch.setattr(
        "app.alarms.service.AlarmRepository.get_lagoon_name",
        lambda **_kwargs: "Ava Lagoons",
    )

    jobs = _route_notifications(
        db=None,
        definition=definition,
        transition=transition,
    )

    assert len(jobs) == 1
    assert jobs[0].channel == "email"
    assert jobs[0].target == "rhenriquez@vigaflow.com"
    assert jobs[0].tag_id == "PT145_R_SCADA"
    assert "reason=Threshold rule: <:1.07" in jobs[0].message
    assert jobs[0].alarm_payload.reason == "umbral_operador:<:1.07"
    assert transition.reason == "umbral_operador:<:1.07"


@pytest.mark.parametrize(
    ("name", "tag_id", "expected"),
    [
        ("PMP01 cambia a falla", "PMP01", "PMP01 changes to fault"),
        ("PMP01 en estado 3", "PMP01", "PMP01 in state 3"),
        (
            "PMP01 sin comunicacion 60 segundos",
            "PMP01",
            "PMP01 communication loss for 60 seconds",
        ),
        ("Falla en bomba PMP01", "PMP01", "Pump fault for PMP01"),
        ("Falla en valvula XV400", "XV400", "Valve fault for XV400"),
        (
            "Laguna tilal_1 sin senal 2.5 horas",
            None,
            "Lagoon tilal_1 signal loss for 2.5 hours",
        ),
        (
            "Perdida de comunicacion en bomba PMP01",
            "PMP01",
            "Communication loss in pump PMP01",
        ),
        ("Falla en válvula XV400", "XV400", "Valve fault for XV400"),
        ("PUMP[1].ST en estado 3", "PUMP[1].ST", "PUMP[1].ST in state 3"),
        ("PUMP1.ST en estado 3", "PUMP[1].ST", "PUMP1.ST en estado 3"),
        ("Pump fault for PMP01", "PMP01", "Pump fault for PMP01"),
        (
            "Falla en bomba PMP01 (custom inspection alarm)",
            "PMP01",
            "Falla en bomba PMP01 (custom inspection alarm)",
        ),
        (
            "Laguna other_site sin senal 2 horas",
            None,
            "Laguna other_site sin senal 2 horas",
        ),
    ],
)
def test_notification_names_translate_only_known_generated_templates(
    name, tag_id, expected
):
    assert (
        notification_alarm_name(name, tag_id=tag_id, lagoon_id="tilal_1")
        == expected
    )


@pytest.mark.parametrize(
    ("reason", "expected"),
    [
        ("comunicacion_restaurada", "Communication restored"),
        ("umbral_operador:<:1.07", "Threshold rule: <:1.07"),
        (
            "umbral_rango:bajo=1.2:alto=3.4",
            "Threshold range: low=1.2:high=3.4",
        ),
        (
            "transicion_estado:1->3:objetivo=[0, 1]->3",
            "State transition: 1->3:target=[0, 1]->3",
        ),
        ("estado_igual_a:3", "State equals: 3"),
        ("estado_en:[1, 3]", "State in: [1, 3]"),
        ("estado_no_en:[0, 1]", "State not in: [0, 1]"),
        (
            "comm_loss_edad_seg:65.75:timeout_seg:60.00",
            "Communication loss age (s): 65.75:timeout (s):60.00",
        ),
        (
            "laguna_sin_senal_edad_seg:7200.50:timeout_seg:7200.00",
            "Lagoon signal loss age (s): 7200.50:timeout (s):7200.00",
        ),
        (
            "laguna_con_senal_edad_seg:2.00:timeout_seg:60.00",
            "Lagoon signal age (s): 2.00:timeout (s):60.00",
        ),
        ("custom_reason:operator_note", "custom_reason:operator_note"),
        ("Communication restored", "Communication restored"),
    ],
)
def test_notification_reasons_preserve_details_and_unknown_values(reason, expected):
    assert notification_alarm_reason(reason) == expected
