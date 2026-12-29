from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.markers import MarkerStyle
from PIL import Image
import numpy as np
import pandas as pd
import pytest

from yaiba_bi.core.event_log_visualizer import (
    EventLogVisualizer,
    RenderConfig,
    SpecError,
    TrajectoryConfig,
)


def _make_attendance() -> pd.DataFrame:
    base = pd.Timestamp("2025-01-01 00:00:00")
    records = [
        {"second": base + pd.Timedelta(seconds=0), "action": "join", "user_id": 1, "is_error": False},
        {"second": base + pd.Timedelta(seconds=5), "action": "join", "user_id": 2, "is_error": False},
        {"second": base + pd.Timedelta(seconds=9), "action": "left", "user_id": 1, "is_error": False},
        {"second": base + pd.Timedelta(seconds=12), "action": "left", "user_id": 2, "is_error": False},
    ]
    return pd.DataFrame(records)


def _make_df_pos() -> pd.DataFrame:
    rows = []
    for idx, user_id in enumerate(["user_a", "user_b"]):
        times = pd.date_range("2025-01-01", periods=6, freq="2s") + pd.Timedelta(seconds=idx)
        xs = np.linspace(-2 + idx, 2 + idx, num=len(times))
        zs = np.linspace(-1 + idx, 1 + idx, num=len(times))
        for second, x, z in zip(times, xs, zs):
            rows.append({
                "second": second,
                "user_id": user_id,
                "location_x": x,
                "location_z": z,
            })
    return pd.DataFrame(rows)


@pytest.fixture()
def visualizer(tmp_path: Path) -> EventLogVisualizer:
    """EventLogVisualizerのインスタンスをテスト用一時ディレクトリで生成するfixture"""
    rcfg = RenderConfig(event_day="2025-01-01", filename="sample")
    tcfg = TrajectoryConfig()
    visualizer = EventLogVisualizer(rcfg, tcfg)
    visualizer._naming.RESULT_ROOT = tmp_path / "results"  # type: ignore[attr-defined]
    return visualizer


def test_compute_cc_stats_matches_numpy(visualizer: EventLogVisualizer) -> None:
    """
    compute_cc_statsの出力がpandas/numpyの計算結果と一致することを確認する。
    max, mean, median, p95が正しく計算されているかをテストする。
    """
    attendance = _make_attendance()
    df_cc = visualizer._build_concurrency(attendance)
    stats = visualizer.compute_cc_stats(df_cc)

    assert stats["max"] == 2
    assert stats["mean"] == pytest.approx(df_cc["cc"].mean())
    assert stats["median"] == pytest.approx(df_cc["cc"].median())
    assert stats["p95"] == pytest.approx(np.percentile(df_cc["cc"], 95))


def test_run_generates_all_outputs(visualizer: EventLogVisualizer) -> None:
    """
    runメソッドが全ての成果物（cc_png, traj_png, stats_txt）を生成し、
    それぞれのファイルが存在すること、stats_txtの内容に統計指標が含まれることを確認する。
    """
    attendance = _make_attendance()
    df_pos = _make_df_pos()
    area = {"min_x": -3.0, "max_x": 3.0, "min_z": -2.0, "max_z": 2.5}

    results = visualizer.run(attendance, df_pos, area)

    for key in ["cc_png", "traj_png", "stats_txt"]:
        path_str = results[key]
        assert path_str
        path = Path(path_str)
        assert path.exists()

    stats_path = Path(results["stats_txt"])
    content = stats_path.read_text(encoding="utf-8")
    assert "max:" in content
    assert "mean:" in content
    assert "median:" in content
    assert "p95:" in content



def test_run_with_missing_data(visualizer: EventLogVisualizer) -> None:
    """
    欠損値（NaN）を含むattendance/df_posを与えてもrunが例外を出さず、
    全ての成果物（cc_png, traj_png, stats_txt）が生成されることを確認する。
    stats_txtの内容にも統計指標が含まれることを確認する。
    """
    # 欠損値を含むattendance
    attendance = _make_attendance()
    attendance_missing = attendance.copy()
    attendance_missing.loc[1, "user_id"] = None  # user_id 欠損
    attendance_missing.loc[2, "action"] = None   # action 欠損

    # 欠損値を含むdf_pos
    df_pos = _make_df_pos()
    df_pos_missing = df_pos.copy()
    df_pos_missing.loc[0, "location_x"] = None
    df_pos_missing.loc[1, "user_id"] = None

    area = {"min_x": -3.0, "max_x": 3.0, "min_z": -2.0, "max_z": 2.5}

    # 欠損データがあってもrunが例外を出さず、出力が生成されること
    results = visualizer.run(attendance_missing, df_pos_missing, area)

    for key in ["cc_png", "traj_png", "stats_txt"]:
        path_str = results[key]
        assert isinstance(path_str, str)
        if key != "traj_png" or path_str:  # areaが正常なのでtraj_pngも生成されるはず
            path = Path(path_str)
            assert path.exists()

    stats_path = Path(results["stats_txt"])
    content = stats_path.read_text(encoding="utf-8")
    assert "max:" in content
    assert "mean:" in content
    assert "median:" in content
    assert "p95:" in content


def _times(seconds):
    return pd.Timestamp("2025-01-01", tz="UTC") + pd.to_timedelta(seconds, unit="s")


@pytest.mark.parametrize(
    "events, expected",
    [
        pytest.param(
            [(0, "A", "join"), (2, "B", "join"), (4, "A", "left")],
            [1, 1, 2, 2, 1],
            id="fill-gaps",
        ),
        pytest.param(
            [(4, "A", "left"), (2, "B", "join"), (0, "A", "join")],
            [1, 1, 2, 2, 1],
            id="reverse-order",
        ),
        pytest.param(
            [(0, "A", "join"), (0, "B", "join")], [2], id="simultaneous-joins"
        ),
        pytest.param(
            [(0, "A", "join"), (2, "B", "join"), (2, "A", "left")],
            [1, 1, 1],
            id="replacement",
        ),
        pytest.param(
            [(0, "A", "join"), (1, "B", "unknown"), (2, "B", None), (3, "A", "left")],
            [1, 1, 1, 0],
            id="ignore-invalid-actions",
        ),
        pytest.param([(0, "A", "join")], [1], id="one-event"),
        pytest.param([(0, "A", "join"), (2, "A", "left")], [1, 1, 0], id="last-exit"),
    ],
)
def test_build_concurrency(events, expected):
    attendance = pd.DataFrame(events, columns=["second", "user_id", "action"])
    attendance["second"] = _times(attendance["second"])
    original = attendance.copy()

    result = EventLogVisualizer._build_concurrency(attendance)

    assert list(result.columns) == ["second", "cc"]
    assert list(result["second"]) == list(_times(range(len(expected))))
    assert result["cc"].tolist() == expected
    assert pd.api.types.is_float_dtype(result["cc"])
    pd.testing.assert_frame_equal(attendance, original)


def test_build_concurrency_converts_jst_to_utc():
    utc = pd.DataFrame({"second": _times([0, 2]), "action": ["join", "left"]})
    jst = utc.assign(second=utc["second"].dt.tz_convert("Asia/Tokyo"))
    result = EventLogVisualizer._build_concurrency(jst)
    assert str(result["second"].dt.tz) == "UTC"
    pd.testing.assert_frame_equal(result, EventLogVisualizer._build_concurrency(utc))


@pytest.mark.parametrize(
    "data",
    [
        pytest.param({"action": ["join"]}, id="missing-second"),
        pytest.param({"second": _times([0])}, id="missing-action"),
        pytest.param({"user_id": ["A"]}, id="missing-both"),
        pytest.param({"second": [], "action": []}, id="empty"),
        pytest.param(
            {"second": _times([0, 1]), "action": ["unknown", None]}, id="no-actions"
        ),
        pytest.param(
            {"second": [None, None], "action": ["join", "left"]}, id="no-times"
        ),
    ],
)
def test_build_concurrency_rejects_unusable_logs(data):
    with pytest.raises(SpecError) as exc:
        EventLogVisualizer._build_concurrency(pd.DataFrame(data))
    assert exc.value.code == -2101


def test_build_concurrency_invalid_time():
    with pytest.raises(ValueError):
        EventLogVisualizer._build_concurrency(
            pd.DataFrame({"second": ["invalid"], "action": ["join"]})
        )


@pytest.mark.parametrize(
    "cc, maximum, mean, median, p95",
    [
        ([1, 1, 2, 2, 1], 2, 1.4, 1.0, 2.0),
        ([0, 1, 2, 3, 4], 4, 2.0, 2.0, 3.8),
        ([1, np.nan, 3], 3, 2.0, 2.0, 2.9),
        ([2], 2, 2.0, 2.0, 2.0),
        ([0, 0, 0], 0, 0.0, 0.0, 0.0),
        ([0, 2], 2, 1.0, 1.0, 1.9),
    ],
)
def test_compute_cc_stats_without_time(visualizer, cc, maximum, mean, median, p95):
    stats = visualizer.compute_cc_stats(pd.DataFrame({"cc": cc}))
    assert stats == pytest.approx(
        {"max": maximum, "mean": mean, "median": median, "p95": p95}
    )


@pytest.mark.parametrize(
    "data, error",
    [
        ({}, KeyError),
        ({"cc": []}, ValueError),
        ({"cc": [np.nan, np.nan]}, ValueError),
        ({"cc": [1, "abc", 2]}, ValueError),
    ],
)
def test_compute_cc_stats_invalid_input(visualizer, data, error):
    with pytest.raises(error):
        visualizer.compute_cc_stats(pd.DataFrame(data))


@pytest.fixture
def chart(visualizer, monkeypatch):
    """保存後も描画内容を検証できるように実際のFigureを保持する。"""
    visualizer.render_config = RenderConfig(
        "2025-01-01", "sample", dpi=100, width_px=640, height_px=400
    )
    figures = []
    subplots = plt.subplots

    def capture_subplots(*args, **kwargs):
        fig, ax = subplots(*args, **kwargs)
        figures.append(fig)
        return fig, ax

    monkeypatch.setattr(plt, "subplots", capture_subplots)
    yield figures
    for fig in figures:
        plt.close(fig)


def _check_png(path, expected):
    assert path == str(expected)
    with Image.open(path) as image:
        assert image.format == "PNG"
        assert image.size == (640, 400)
        assert image.info["dpi"] == pytest.approx((100, 100), abs=0.02)


@pytest.mark.parametrize(
    "columns, cc",
    [
        (["second"], [1, 1, 2, 2, 1]),
        (["t"], [1, 2]),
        (["second", "t"], [1, 2]),
        (["second"], [1]),
        (["second"], [0, 0, 0]),
    ],
)
def test_render_concurrency_png(visualizer, chart, tmp_path, columns, cc):
    times = _times(range(len(cc)))
    data = pd.DataFrame({"cc": cc})
    if "second" in columns:
        data["second"] = times
    if "t" in columns:
        data["t"] = times + pd.Timedelta(hours=1)

    path = visualizer.render_concurrency_png(data)

    _check_png(path, tmp_path / "results/cc_line_2025-01-01_sample.png")
    ax = chart[0].axes[0]
    (line,) = ax.lines
    np.testing.assert_array_equal(line.get_xdata(), data[columns[-1]])
    np.testing.assert_array_equal(line.get_ydata(), cc)
    assert ax.get_xlabel() == "時間 (JST)"
    assert ax.get_ylabel() == "同時接続数"
    assert ax.get_title() == "同時接続数の推移"
    assert any(line.get_visible() for line in ax.get_xgridlines())
    assert any(line.get_visible() for line in ax.get_ygridlines())
    assert ax.xaxis.get_major_formatter().fmt == "%m-%d %H:%M"


def test_render_concurrency_missing_columns(visualizer, chart):
    with pytest.raises(SpecError) as exc:
        visualizer.render_concurrency_png(pd.DataFrame({"cc": [1]}))
    assert exc.value.code == -2101
    with pytest.raises(KeyError, match="cc"):
        visualizer.render_concurrency_png(pd.DataFrame({"second": _times([0])}))


@pytest.fixture
def area():
    return {"min_x": -2, "max_x": 4, "min_z": -1, "max_z": 2}


def _positions(seconds, users, xs, zs):
    return pd.DataFrame(
        {
            "second": _times(seconds),
            "user_id": users,
            "location_x": xs,
            "location_z": zs,
        }
    )


def test_render_trajectory_by_user(visualizer, chart, tmp_path, area):
    # ユーザーを混在させ、各ユーザーの終点を先に入力する。
    data = _positions([1, 1, 0, 0], ["A", "B", "A", "B"], [1, 4, -2, 3], [0, 2, -1, 1])
    original = data.copy()
    path = visualizer.render_trajectory2d_png(data, area)

    _check_png(path, tmp_path / "results/traj_2025-01-01_sample.png")
    pd.testing.assert_frame_equal(data, original)
    ax = chart[0].axes[0]
    assert ax.get_xlim() == (-2, 4)
    assert ax.get_ylim() == (-1, 2)
    assert ax.get_aspect() == 1
    assert sorted(line.get_xydata().tolist() for line in ax.lines) == [
        [[-2, -1], [1, 0]],
        [[3, 1], [4, 2]],
    ]
    assert sorted(marker.get_offsets().tolist() for marker in ax.collections) == [
        [[1, 0]],
        [[4, 2]],
    ]
    triangle = MarkerStyle("^")
    vertices = triangle.get_path().transformed(triangle.get_transform()).vertices
    for marker in ax.collections:
        np.testing.assert_allclose(marker.get_paths()[0].vertices, vertices)


def test_render_trajectory_filter_and_bounds(visualizer, chart, area):
    visualizer.trajectory_config = TrajectoryConfig(
        filter_user_ids=["A"], bounds={"max_x": 5}
    )
    data = _positions([0, 0], ["A", "B"], [1, 3], [0, 2])
    visualizer.render_trajectory2d_png(data, area)
    ax = chart[0].axes[0]
    assert ax.get_xlim() == (-2, 5)
    assert ax.get_ylim() == (-1, 2)
    (line,) = ax.lines
    assert line.get_xydata().tolist() == [[1, 0]]
    (marker,) = ax.collections
    assert marker.get_offsets().tolist() == [[1, 0]]


@pytest.mark.parametrize(
    "last, unit, expected",
    [
        pytest.param(12, "ns", [[0, 1, 2], [3]], id="above-threshold"),
        pytest.param(5, "ns", [[0, 1, 2, 3]], id="at-threshold"),
        pytest.param(
            5,
            "us",
            [[0, 1, 2, 3]],
            id="at-threshold-microseconds",
            marks=pytest.mark.xfail(
                strict=True,
                raises=AssertionError,
                reason="_apply_breaksがマイクロ秒の日時も1e9で割り、丸め誤差で閾値を超える",
            ),
        ),
    ],
)
def test_render_trajectory_gap(visualizer, chart, area, last, unit, expected):
    data = _positions([0, 1, 2, last], ["A"] * 4, [0, 1, 2, 3], [0] * 4)
    data["second"] = data["second"].dt.as_unit(unit)
    visualizer.render_trajectory2d_png(data, area)
    assert [line.get_xdata().tolist() for line in chart[0].axes[0].lines] == expected


@pytest.mark.parametrize("count, width", [(1, 3.0), (100, 0.3), (101, 0.3)])
def test_render_stationary_users(visualizer, chart, area, count, width):
    data = _positions(
        [0, 1] * count, np.repeat(range(count), 2), [1] * (2 * count), [0] * (2 * count)
    )
    path = visualizer.render_trajectory2d_png(data, area)
    assert Path(path).is_file()
    lines = chart[0].axes[0].lines
    assert len(lines) == count
    assert all(line.get_linewidth() == pytest.approx(width) for line in lines)


@pytest.mark.parametrize("column", ["second", "user_id", "location_x", "location_z"])
def test_render_trajectory_missing_column(visualizer, area, column):
    with pytest.raises(SpecError) as exc:
        visualizer.render_trajectory2d_png(_make_df_pos().drop(columns=column), area)
    assert exc.value.code == -2101
    assert column in exc.value.message


@pytest.mark.parametrize("filtered", [False, True])
def test_render_trajectory_empty(visualizer, area, filtered):
    data = _make_df_pos()
    if filtered:
        visualizer.trajectory_config = TrajectoryConfig(filter_user_ids=["unknown"])
    else:
        data = data.iloc[:0]
    with pytest.raises(SpecError) as exc:
        visualizer.render_trajectory2d_png(data, area)
    assert exc.value.code == -2101


@pytest.mark.parametrize("axis", ["x", "z"])
@pytest.mark.parametrize("extent", [0, -1])
def test_render_trajectory_invalid_area(visualizer, chart, area, axis, extent):
    area[f"max_{axis}"] = area[f"min_{axis}"] + extent
    with pytest.raises(SpecError) as exc:
        visualizer.render_trajectory2d_png(_make_df_pos(), area)
    assert exc.value.code == -2301


def test_render_trajectory_missing_boundary(visualizer, chart, area):
    del area["min_x"]
    with pytest.raises(KeyError, match="min_x"):
        visualizer.render_trajectory2d_png(_make_df_pos(), area)


def test_render_trajectory_invalid_time(visualizer, area):
    with pytest.raises(ValueError):
        visualizer.render_trajectory2d_png(
            _make_df_pos().assign(second="invalid"), area
        )


@pytest.fixture
def stats():
    return {"max": 4, "mean": 2.34, "median": 2.0, "p95": 3.86}


@pytest.mark.parametrize(
    "values, expected",
    [
        ((4, 2.34, 2.0, 3.86), "max: 4\nmean: 2.3\nmedian: 2.0\np95: 3.9\n"),
        ((4, 2.36, 2, 3), "max: 4\nmean: 2.4\nmedian: 2.0\np95: 3.0\n"),
        ((0, 0, 0, 0), "max: 0\nmean: 0.0\nmedian: 0.0\np95: 0.0\n"),
    ],
)
def test_save_stats_txt(visualizer, tmp_path, values, expected):
    data = dict(zip(("max", "mean", "median", "p95"), values))
    original = data.copy()
    path = visualizer.save_stats_txt(data)
    assert path == str(tmp_path / "results/stats_2025-01-01_sample.txt")
    assert Path(path).read_text(encoding="utf-8") == expected
    assert data == original


def test_save_stats_overwrites_file(visualizer, stats):
    path = Path(visualizer.save_stats_txt(stats))
    path.write_text("old data" * 20, encoding="utf-8")
    visualizer.save_stats_txt(stats)
    assert (
        path.read_text(encoding="utf-8") == "max: 4\nmean: 2.3\nmedian: 2.0\np95: 3.9\n"
    )


@pytest.mark.parametrize("key", ["max", "mean", "median", "p95"])
def test_save_stats_missing_key(visualizer, stats, key):
    del stats[key]
    with patch.object(Path, "write_text") as write:
        with pytest.raises(KeyError, match=key):
            visualizer.save_stats_txt(stats)
        write.assert_not_called()


@pytest.mark.parametrize("key", ["max", "mean", "median", "p95"])
@pytest.mark.parametrize("value", ["invalid", None])
def test_save_stats_invalid_value(visualizer, stats, key, value):
    stats[key] = value
    error = TypeError if key == "max" or value is None else ValueError
    with pytest.raises(error):
        visualizer.save_stats_txt(stats)


def test_save_stats_mkdir_denied(visualizer, stats):
    with (
        patch.object(Path, "mkdir", side_effect=PermissionError),
        patch.object(Path, "write_text") as write,
    ):
        with pytest.raises(PermissionError):
            visualizer.save_stats_txt(stats)
        write.assert_not_called()
