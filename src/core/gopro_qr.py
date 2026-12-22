"""
GoPro Labs QR code command builder and image generator.

Generates scannable QR codes for configuring GoPro cameras with the RSP
underwater photogrammetry sync script (`uwp`) across supported camera models
and White Balance presets. Uses OpenCV's built-in QRCodeEncoder so no extra
third-party dependency is required.
"""

from dataclasses import dataclass
from typing import Dict, Tuple

import cv2
import numpy as np


@dataclass(frozen=True)
class CameraProfile:
    """Configuration metadata for a GoPro Labs camera family."""

    id: str
    label: str
    short_name: str
    command_prefix: str


@dataclass(frozen=True)
class WhiteBalanceOption:
    """White balance preset mapped to its GoPro Labs command token."""

    id: str
    label: str
    token: str


# Supported GoPro Labs camera profiles (matches README supported camera list
# plus the Mission 1 series).
CAMERA_PROFILES: Tuple[CameraProfile, ...] = (
    CameraProfile(
        id="hero",
        label="HERO 7\u201313 Black, HERO11 Mini, HERO5 Session",
        short_name="hero_7_13",
        command_prefix="",
    ),
    CameraProfile(
        id="mission1",
        label="GoPro Mission 1 (1 / 1 Pro / 1 Pro ILS)",
        short_name="mission1",
        command_prefix="*STBY=1",
    ),
)

WHITE_BALANCE_OPTIONS: Tuple[WhiteBalanceOption, ...] = (
    WhiteBalanceOption(id="auto", label="Auto", token="wA"),
    WhiteBalanceOption(id="5500k", label="5500K", token="w55"),
    WhiteBalanceOption(id="6500k", label="6500K", token="w65"),
)

_CAMERA_BY_ID: Dict[str, CameraProfile] = {p.id: p for p in CAMERA_PROFILES}
_WB_BY_ID: Dict[str, WhiteBalanceOption] = {w.id: w for w in WHITE_BALANCE_OPTIONS}

DEFAULT_CAMERA_ID = "hero"
DEFAULT_WB_ID = "auto"

# Core RSP GoPro Labs setup command template:
#   !MQRDR=0        Disable QR code scanning during capture (permanent)
#   !MBOOT="!Luwp"  Load and execute saved script "uwp" on cold boot
#   !SAVEuwp=...    Save the photo + IMU shake-trigger sync script:
#     !mP           Photo mode
#     fS            Digital lens / FOV
#     cF            Flat color profile
#     {wb}          White balance (wA = Auto, w55 = 5500K, w65 = 6500K)
#     oR1           Lock orientation upright
#     i8M1          ISO max 800, ISO min 100
#     sH            Sharpness high
#     oV9           Beep volume maximum
#     g             GPS / camera option
#     mPR           Pro UX mode
#     oS0           Screen saver off (never)
#     !SI1D1H5!R    IMU shake trigger (sensitivity 1, delay 1s, hold 5s) + repeat
_COMMAND_TEMPLATE = (
    '{prefix}!MQRDR=0!MBOOT="!Luwp"'
    '!SAVEuwp=!mPfScF{wb}oR1i8M1sHoV9gmPRoS0!SI1D1H5!R'
)


def get_camera_profile(camera_id: str) -> CameraProfile:
    """Return the CameraProfile for camera_id, raising KeyError if unknown."""
    try:
        return _CAMERA_BY_ID[camera_id]
    except KeyError:
        raise KeyError(f"Unknown GoPro camera profile: {camera_id!r}") from None


def get_white_balance_option(wb_id: str) -> WhiteBalanceOption:
    """Return the WhiteBalanceOption for wb_id, raising KeyError if unknown."""
    try:
        return _WB_BY_ID[wb_id]
    except KeyError:
        raise KeyError(f"Unknown white balance option: {wb_id!r}") from None


def build_command(camera_id: str = DEFAULT_CAMERA_ID,
                  wb_id: str = DEFAULT_WB_ID) -> str:
    """Build the GoPro Labs QR command string for the given camera and WB."""
    camera = get_camera_profile(camera_id)
    wb = get_white_balance_option(wb_id)
    return _COMMAND_TEMPLATE.format(prefix=camera.command_prefix, wb=wb.token)


def generate_qr_image(command: str,
                      target_size: int = 380,
                      quiet_zone_modules: int = 4) -> np.ndarray:
    """Encode a GoPro Labs command string into a crisp grayscale uint8 QR image.

    Pads with a white quiet zone of `quiet_zone_modules` modules (required by
    the QR specification and critical for scanning off a dark UI) and upscales
    using integer nearest-neighbor scaling so module edges stay razor-sharp.
    """
    params = cv2.QRCodeEncoder_Params()
    params.correction_level = cv2.QRCodeEncoder_CORRECT_LEVEL_M
    encoder = cv2.QRCodeEncoder.create(params)

    matrix = encoder.encode(command)
    padded = np.pad(
        matrix,
        pad_width=quiet_zone_modules,
        mode="constant",
        constant_values=255,
    )

    modules = padded.shape[0]
    scale = max(1, target_size // modules)
    pixel_size = modules * scale
    img = cv2.resize(padded, (pixel_size, pixel_size), interpolation=cv2.INTER_NEAREST)
    return np.ascontiguousarray(img, dtype=np.uint8)


def default_export_filename(camera_id: str, wb_id: str) -> str:
    """Suggest a descriptive PNG filename when exporting a QR code."""
    camera = get_camera_profile(camera_id)
    wb = get_white_balance_option(wb_id)
    return f"rsp_gopro_qr_{camera.short_name}_wb_{wb.id}.png"


GOPRO_REMINDER_TEXT = (
    "GoPro Labs firmware is required to scan this QR code (see Documentation).\n"
    "Remember to manually turn on the Intervalometer function on the GoPro."
)
