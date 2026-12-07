"""認識サービスのモデル選択と、画像入力形式の検証。"""
import io
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.services import recognition_service as service


@pytest.mark.parametrize('training_run', ['mahjong_train_v3', 'mahjong_train'])
def test_trained_model_is_resolved_from_project_root(tmp_path, monkeypatch, training_run):
    model_path = tmp_path / 'runs' / 'detect' / training_run / 'weights' / 'best.pt'
    model_path.parent.mkdir(parents=True)
    model_path.touch()
    analyze = Mock(return_value=['5mr'])
    monkeypatch.setattr(service, 'PROJECT_ROOT', str(tmp_path))
    monkeypatch.setitem(sys.modules, 'ml.recognition', SimpleNamespace(analyze_hand_from_image=analyze))
    assert service.detect_tiles(b'image') == ['5mr']
    analyze.assert_called_once_with(b'image', str(model_path))


def test_missing_trained_model_does_not_use_generic_yolo(tmp_path, monkeypatch):
    (tmp_path / 'yolov8m.pt').touch()
    analyze = Mock()
    monkeypatch.setattr(service, 'PROJECT_ROOT', str(tmp_path))
    monkeypatch.setitem(sys.modules, 'ml.recognition', SimpleNamespace(analyze_hand_from_image=analyze))
    with pytest.raises(FileNotFoundError):
        service.detect_tiles(b'image')
    analyze.assert_not_called()


@pytest.mark.parametrize('image_format', ['PNG', 'HEIF'])
def test_image_formats_and_exif_orientation(image_format, monkeypatch):
    pytest.importorskip('ultralytics')
    from PIL import Image
    import pillow_heif
    from ml import recognition

    image = Image.new('RGB', (8, 4), 'white')
    if image_format == 'PNG':
        image.getexif()[274] = 6
    buffer = io.BytesIO()
    if image_format == 'HEIF':
        pillow_heif.from_pillow(image).save(buffer)
    else:
        image.save(buffer, format=image_format, exif=image.getexif())
    model = Mock(return_value=[SimpleNamespace(boxes=[])])
    monkeypatch.setattr(recognition, 'YOLO', Mock(return_value=model))
    assert recognition.analyze_hand_from_image(buffer.getvalue(), 'model.pt') == []
    expected_size = (4, 8) if image_format == 'PNG' else (8, 4)
    assert model.call_args.args[0].size == expected_size


def test_invalid_image_is_a_value_error(monkeypatch):
    pytest.importorskip('ultralytics')
    from ml import recognition

    monkeypatch.setattr(recognition, 'YOLO', Mock())
    with pytest.raises(ValueError, match='画像データが不正'):
        recognition.analyze_hand_from_image(b'not an image', 'model.pt')


def test_single_image_cli_does_not_reference_folder_only_variables(tmp_path, monkeypatch):
    ultralytics = pytest.importorskip('ultralytics')
    import runpy
    from pathlib import Path

    script = Path(__file__).resolve().parents[2] / 'ml' / 'recognition.py'
    monkeypatch.setattr(ultralytics, 'YOLO', Mock())
    monkeypatch.chdir(tmp_path)
    # 単一画像モードは、画像がない場合も結果表示まで進み終了する。
    runpy.run_path(str(script), run_name='__main__')
