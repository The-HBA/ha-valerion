"""Tests for the known and learned setting locks."""

from __future__ import annotations

import json

from custom_components.valerion.lib import (
    HdrFormat,
    LearnedLock,
    LockTable,
    SignalInfo,
    protocol,
)

GAMMA = protocol.GAMMA.code
TONE_MAPPING = protocol.DYNAMIC_TONE_MAPPING.code
LASER = protocol.LASER_LEVEL.code
LENS_SHIFT = protocol.LENS_SHIFT_MENU.code
MOTION = protocol.MOTION_ENHANCEMENT.code
ASPECT_RATIO = protocol.ASPECT_RATIO.code

#: An MVC film on the Pro2: 3D frame packing, reported as SDR.
THREE_D = SignalInfo.parse("1920*2205p@24Hz 0 3 1 0 0")


def signal(hdr: HdrFormat) -> SignalInfo:
    """Return a 4K signal in the given HDR format."""
    return SignalInfo.parse(f"3840*2160p@24Hz 0 3 1 {hdr.value} 0")


def test_known_locks_apply_in_every_picture_mode() -> None:
    table = LockTable()
    assert table.locked(signal(HdrFormat.SDR), "Theater") == {TONE_MAPPING}
    assert table.locked(signal(HdrFormat.DOLBY_VISION), "Dolby Vision Dark") == {
        GAMMA,
        TONE_MAPPING,
    }
    assert table.locked(signal(HdrFormat.HDR10), "HDR Theater") == {GAMMA}
    assert table.locked(signal(HdrFormat.HDR10_PLUS), "HDR10+ Game") == {GAMMA, TONE_MAPPING}
    assert table.locked(signal(HdrFormat.HLG), "IMAX Mode") == {GAMMA, TONE_MAPPING}
    assert table.locked(None, "Theater") == frozenset()


def test_learned_lock_holds_only_for_its_format_and_mode() -> None:
    table = LockTable()
    assert table.learn(signal(HdrFormat.HLG), "FILMMAKER MODE", LASER)
    assert LASER in table.locked(signal(HdrFormat.HLG), "FILMMAKER MODE")
    assert LASER not in table.locked(signal(HdrFormat.HLG), "HDR Theater")
    assert LASER not in table.locked(signal(HdrFormat.SDR), "FILMMAKER MODE")


def test_learning_a_known_or_repeated_lock_changes_nothing() -> None:
    table = LockTable()
    assert not table.learn(signal(HdrFormat.DOLBY_VISION), "Dolby Vision Bright", GAMMA)
    assert table.learn(signal(HdrFormat.HLG), "HDR Standard", LASER)
    assert not table.learn(signal(HdrFormat.HLG), "HDR Standard", LASER)
    assert table.learned == (LearnedLock("hlg", "HDR Standard", LASER),)


def test_3d_has_its_own_known_locks() -> None:
    table = LockTable()
    assert table.locked(THREE_D, "FILMMAKER MODE") == {ASPECT_RATIO, MOTION, TONE_MAPPING}
    assert table.locked(signal(HdrFormat.SDR), "FILMMAKER MODE") == {TONE_MAPPING}


def test_lock_learned_in_3d_does_not_hold_for_2d() -> None:
    # 3D reads as SDR; a lock learned there must not grey out 2D SDR films.
    table = LockTable()
    assert table.learn(THREE_D, "FILMMAKER MODE", LASER)
    assert table.learned == (LearnedLock("3d", "FILMMAKER MODE", LASER),)
    assert LASER in table.locked(THREE_D, "FILMMAKER MODE")
    assert LASER not in table.locked(signal(HdrFormat.SDR), "FILMMAKER MODE")
    assert not table.learn(THREE_D, "FILMMAKER MODE", MOTION)  # already known


def test_lock_without_signal_is_kept_apart() -> None:
    table = LockTable()
    table.learn(None, "Standard", ASPECT_RATIO)
    assert table.locked(None, "Standard") == {ASPECT_RATIO}
    assert table.locked(SignalInfo.parse("0*0p@0Hz 0 0 0 0 0"), "Standard") == {ASPECT_RATIO}
    assert table.locked(signal(HdrFormat.SDR), "Standard") == {TONE_MAPPING}


def test_firmware_change_clears_learned_locks() -> None:
    table = LockTable()
    assert table.check_firmware("V02.01.00E.Q0718")  # first firmware seen
    table.learn(signal(HdrFormat.HLG), "FILMMAKER MODE", LASER)
    assert not table.check_firmware("V02.01.00E.Q0718")
    assert not table.check_firmware(None)
    assert table.learned
    assert table.check_firmware("V02.02.00E.Q0901")
    assert table.learned == ()
    assert table.firmware == "V02.02.00E.Q0901"


def test_locks_learned_before_the_firmware_was_known_survive_its_arrival() -> None:
    table = LockTable()
    table.learn(signal(HdrFormat.HLG), "FILMMAKER MODE", LASER)
    assert table.check_firmware("V02.01.00E.Q0718")
    assert table.learned


def test_clear() -> None:
    table = LockTable()
    assert not table.clear()
    table.learn(signal(HdrFormat.HLG), "FILMMAKER MODE", LASER)
    assert table.clear()
    assert table.locked(signal(HdrFormat.HLG), "FILMMAKER MODE") == {GAMMA, TONE_MAPPING}


def test_round_trip_through_json() -> None:
    table = LockTable("V02.01.00E.Q0718")
    table.learn(signal(HdrFormat.HLG), "FILMMAKER MODE", LASER)
    table.learn(None, "Standard", protocol.ASPECT_RATIO.code)
    table.mark_unsupported(LENS_SHIFT)
    stored = json.loads(json.dumps(table.as_dict()))
    assert stored == {
        "firmware": "V02.01.00E.Q0718",
        "learned": [
            {"hdr": "hlg", "picture_mode": "FILMMAKER MODE", "code": LASER},
            {"hdr": "no_signal", "picture_mode": "Standard", "code": protocol.ASPECT_RATIO.code},
        ],
        "unsupported": [LENS_SHIFT],
        "refused": [],
    }
    restored = LockTable.from_dict(stored)
    assert restored.firmware == table.firmware
    assert restored.learned == table.learned
    assert restored.unsupported == {LENS_SHIFT}


def test_unsupported_commands_are_remembered_until_cleared() -> None:
    table = LockTable()
    assert table.mark_unsupported(LENS_SHIFT)
    assert not table.mark_unsupported(LENS_SHIFT)
    assert table.unsupported == {LENS_SHIFT}
    assert table.clear()
    assert table.unsupported == frozenset()
    assert not table.clear()


def test_firmware_change_clears_unsupported_commands() -> None:
    table = LockTable("V02.01.00E.Q0718", unsupported=(LENS_SHIFT,))
    assert table.check_firmware("V02.02.00E.Q0901")
    assert table.unsupported == frozenset()


def test_stored_tables_without_unsupported_still_load() -> None:
    assert LockTable.from_dict({"firmware": "V1", "learned": []}).unsupported == frozenset()
    assert LockTable.from_dict({"unsupported": "LSMN"}).unsupported == frozenset()


def test_from_dict_tolerates_missing_and_malformed_data() -> None:
    assert LockTable.from_dict(None).learned == ()
    restored = LockTable.from_dict(
        {
            "firmware": 5,
            "learned": [
                {"hdr": "sdr"},
                "junk",
                {"hdr": "sdr", "picture_mode": "Vivid", "code": LASER},
            ],
        }
    )
    assert restored.firmware is None
    assert restored.learned == (LearnedLock("sdr", "Vivid", LASER),)


def test_refused_value_learned() -> None:
    table = LockTable("V1")
    assert table.mark_refused(MOTION, "2")
    assert not table.mark_refused(MOTION, "2")
    assert table.refused == {(MOTION, "2")}
    stored = json.loads(json.dumps(table.as_dict()))
    assert stored["refused"] == [{"code": MOTION, "value": "2"}]
    assert LockTable.from_dict(stored).refused == {(MOTION, "2")}
    # Old store files have no refused values and load unchanged.
    assert LockTable.from_dict({"firmware": "V1", "learned": []}).refused == frozenset()
    assert LockTable.from_dict({"refused": [{"code": MOTION}, 5]}).refused == frozenset()
    assert table.clear()
    assert table.refused == frozenset()


def test_refused_value_cleared_on_firmware() -> None:
    table = LockTable("V1", refused=((MOTION, "2"),))
    assert table.check_firmware("V2")
    assert table.refused == frozenset()


def test_refused_value_not_learned_for_aspect() -> None:
    table = LockTable()
    assert not table.mark_refused(ASPECT_RATIO, "4")
    assert not table.mark_refused(protocol.COLOR_TEMPERATURE.code, "3")
    assert table.refused == frozenset()
