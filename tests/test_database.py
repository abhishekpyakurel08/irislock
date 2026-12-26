import stat

from irislock.database import BiometricStore
from irislock.errors import StorageError


def test_database_stores_templates_with_private_permissions(tmp_path) -> None:
    data_dir = tmp_path / "irislock-data"
    store = BiometricStore(data_dir)
    store.save_template("alice", b"serialized-model", 5)

    assert stat.S_IMODE(data_dir.stat().st_mode) == 0o700
    assert stat.S_IMODE(store.path.stat().st_mode) == 0o600
    assert store.load_templates()[0].model == b"serialized-model"
    assert store.list_users()[0].sample_count == 5


def test_reenrollment_replaces_template_and_remove_deletes_user(tmp_path) -> None:
    store = BiometricStore(tmp_path / "data")
    store.save_template("alice", b"old-model", 3)
    store.save_template("alice", b"new-model", 8)

    template = store.load_templates()[0]
    assert template.model == b"new-model"
    assert template.sample_count == 8
    assert store.remove_user("alice")
    assert not store.list_users()
    assert not store.remove_user("alice")


def test_database_rejects_an_existing_world_readable_file(tmp_path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir(mode=0o700)
    database_path = data_dir / "biometrics.sqlite3"
    database_path.write_bytes(b"")
    database_path.chmod(0o644)

    store = BiometricStore(data_dir)
    try:
        store.list_users()
    except StorageError as exc:
        assert "permissions are too broad" in str(exc)
    else:
        raise AssertionError("Insecure database permissions should be rejected.")
