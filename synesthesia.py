import colorsys

FNV_OFFSET = 0x811C9DC5  # 2166136261, FNV-1 32-bit offset basis
FNV_PRIME = 0x01000193  # FNV-1a 32-bit prime


def fnv1a_32(value: str) -> int:
    """
    Compute the FNV-1a (32-bit) hash of a given data string.
    https://en.wikipedia.org/wiki/Fowler–Noll–Vo_hash_function
    """
    output = FNV_OFFSET
    for v in value:
        output ^= ord(v)
        output *= FNV_PRIME
        output &= 0xFFFFFFFF  # Use 32-bit arithmetic
    return output


def to_hsl(v: int) -> tuple[int, int, int]:
    # Extract HSL components from the integer hash value
    return (v >> 20) & 0xFF, (v >> 12) & 0xFF, (v >> 4) & 0xFF


def background(value: str) -> str:
    """
    Returns an RGB hex code for the string, which is usable as a background color when using white text.
    """
    h, s, l = to_hsl(fnv1a_32(value))
    r, g, b = colorsys.hls_to_rgb(h / 255, (l / 255) * 0.3 + 0.2, s / 255 * 0.8 + 0.1)
    return f"#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}"


def hex_to_rgb(hex_code: str) -> tuple[int, ...]:
    s = hex_code.strip().lstrip("#")
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    if len(s) != 6:
        raise ValueError(f"Invalid hex color: {hex_code}")
    return tuple(int(s[i : i + 2], 16) for i in (0, 2, 4))


def _srgb_to_linear(c: float) -> float:
    # c in [0,1]
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(rgb: tuple[int, ...]) -> float:
    r, g, b = [x / 255.0 for x in rgb]
    R = _srgb_to_linear(r)
    G = _srgb_to_linear(g)
    B = _srgb_to_linear(b)
    # WCAG 2.x luminance
    return 0.2126 * R + 0.7152 * G + 0.0722 * B


def contrast_ratio(L1: float, L2: float) -> float:
    # L1 >= L2
    return (L1 + 0.05) / (L2 + 0.05)


def best_text_color(
    bg_hex: str,
    light_hex: str = "#FFFFFF",
    dark_hex: str = "#000000",
):
    """
    Choose light or dark text for a background color by WCAG contrast ratio.
    Returns `light_hex` or `dark_hex`. If return_contrast=True, also returns
    (chosen_hex, contrast_ratio).
    """
    L_bg = relative_luminance(hex_to_rgb(bg_hex))
    L_light = relative_luminance(hex_to_rgb(light_hex))
    L_dark = relative_luminance(hex_to_rgb(dark_hex))

    cr_light = contrast_ratio(max(L_bg, L_light), min(L_bg, L_light))
    cr_dark = contrast_ratio(max(L_bg, L_dark), min(L_bg, L_dark))

    # To calculate contrast: (cr_light if chosen == light_hex else cr_dark)
    return light_hex if cr_light >= cr_dark else dark_hex


def shift(base_hex: str, value: str, amount: float = 0.25) -> str:
    """
    Adjust the lightness of `base_hex` deterministically based on `value`.

    The hash of `value` produces a signed offset in [-amount, +amount] which is
    added to the base color's lightness (HLS), then clamped to [0, 1].

    base_hex: Starting color as a hex string (e.g. "#3366cc").
    value: Text string used to derive the lightness shift.
    amount: Maximum absolute lightness shift (0.0 - 1.0). Default 0.25.

    Returns an RGB hex code for the shifted color.
    """
    r, g, b = (c / 255.0 for c in hex_to_rgb(base_hex))
    h, l, s = colorsys.rgb_to_hls(r, g, b)

    # Map hash to [-amount, +amount]. Use 16 bits for a smooth distribution.
    hashed = fnv1a_32(value)
    offset = ((hashed & 0xFFFF) / 0xFFFF) * 2 * amount - amount

    new_l = max(0.0, min(1.0, l + offset))
    nr, ng, nb = colorsys.hls_to_rgb(h, new_l, s)
    return f"#{int(nr*255):02x}{int(ng*255):02x}{int(nb*255):02x}"
