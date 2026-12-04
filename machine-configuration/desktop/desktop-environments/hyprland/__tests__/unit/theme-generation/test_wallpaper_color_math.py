import pytest

import wallpaper_color_math as color_math


def test_yiq_luminance_spans_black_to_white_and_weights_green_over_blue():
    assert color_math.calculate_yiq_luminance(0, 0, 0) == 0
    assert color_math.calculate_yiq_luminance(255, 255, 255) == 255
    assert color_math.calculate_yiq_luminance(
        0, 255, 0
    ) > color_math.calculate_yiq_luminance(0, 0, 255)


@pytest.mark.parametrize(
    ("percentage", "expected"),
    [(0.0, (0, 0, 0)), (1.0, (100, 200, 50)), (0.5, (50, 100, 25))],
)
def test_darken_scales_each_channel_by_the_percentage(percentage, expected):
    assert color_math.darken_color_by_percentage((100, 200, 50), percentage) == expected


@pytest.mark.parametrize(
    ("percentage", "expected"),
    [(0.0, (100, 100, 100)), (1.0, (255, 255, 255))],
)
def test_lighten_moves_each_channel_toward_white(percentage, expected):
    assert (
        color_math.lighten_color_by_percentage((100, 100, 100), percentage) == expected
    )


@pytest.mark.parametrize(
    ("first_hue", "second_hue", "expected"),
    [(0.5, 0.5, 0.0), (0.0, 0.5, 0.5), (0.9, 0.1, 0.2), (0.0, 0.05, 0.05)],
)
def test_hue_distance_is_the_shorter_way_around_the_circle(
    first_hue, second_hue, expected
):
    assert color_math.hue_distance(first_hue, second_hue) == pytest.approx(expected)


def test_saturate_and_brighten_increases_saturation():
    muted_green = (80, 100, 80)
    result = color_math.saturate_and_brighten_color(
        muted_green, saturation_boost=0.8, target_lightness=0.45
    )
    original_saturation = color_math.color_to_hls(muted_green)[2]
    result_saturation = color_math.color_to_hls(result)[2]
    assert result_saturation > original_saturation


def test_saturate_and_brighten_preserves_hue():
    green = (40, 160, 60)
    result = color_math.saturate_and_brighten_color(
        green, saturation_boost=0.6, target_lightness=0.45
    )
    original_hue = color_math.color_to_hls(green)[0]
    result_hue = color_math.color_to_hls(result)[0]
    assert abs(original_hue - result_hue) < 0.01


@pytest.mark.parametrize(
    ("color", "expected"),
    [((0, 0, 0), "#000000"), ((255, 255, 255), "#ffffff"), ((255, 0, 0), "#ff0000")],
)
def test_format_rgb_as_hex_string(color, expected):
    assert color_math.format_rgb_as_hex_string(color) == expected
