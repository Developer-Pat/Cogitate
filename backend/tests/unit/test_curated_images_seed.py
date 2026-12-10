"""The curated image seed — once per install, additive, and it must not undo a deletion.

The bug this pins (measured on the install target, 2026-12-10): a fresh install's store held
2 of the 15 shipped images — the two faces the shipped-agent seed copies — because nothing
copied the pool. The fix is a `system_flags`-guarded copy at first boot. The trap it must not
fall into: an additive copy at EVERY boot would resurrect a curated image the user deleted on
purpose, which the 2026-08-11 doctrine explicitly allows.
"""

from __future__ import annotations

import struct
import zlib

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.assets import curated
from app.infrastructure.database.models import SystemFlag


def _tiny_png(red: int = 255) -> bytes:
    def chunk(t: bytes, d: bytes) -> bytes:
        c = t + d
        return struct.pack(">I", len(d)) + c + struct.pack(">I", zlib.crc32(c))

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(b"\x00" + bytes([red, 0, 0])))
        + chunk(b"IEND", b"")
    )


@pytest.fixture
def pool_and_store(tmp_path, monkeypatch):
    """A fake pool of two curated images and an empty store, wired into the module."""
    pool = tmp_path / "assets" / "agent-images"
    store = tmp_path / "data" / "profile_images"
    pool.mkdir(parents=True)
    store.mkdir(parents=True)
    (pool / "bob.png").write_bytes(_tiny_png(red=10))
    (pool / "kimi.png").write_bytes(_tiny_png(red=20))

    monkeypatch.setattr(curated, "curated_images_dir", lambda: pool)
    monkeypatch.setattr(curated, "profile_images_dir", lambda: store)
    return pool, store


class TestCopyMissing:
    def test_copies_only_what_is_missing(self, pool_and_store):
        pool, store = pool_and_store
        (store / "bob.png").write_bytes(b"the user replaced this")

        copied, skipped = curated.copy_missing(pool, store)

        assert copied == ["kimi.png"]
        assert skipped == 1
        assert (store / "bob.png").read_bytes() == b"the user replaced this"
        assert (store / "kimi.png").exists()

    def test_uploads_are_untouched(self, pool_and_store):
        pool, store = pool_and_store
        (store / "img_abc123.png").write_bytes(b"a user upload")

        curated.copy_missing(pool, store)

        assert (store / "img_abc123.png").read_bytes() == b"a user upload"

    def test_absent_pool_is_not_an_error(self, tmp_path):
        copied, skipped = curated.copy_missing(tmp_path / "nope", tmp_path / "store")
        assert copied == [] and skipped == 0


class TestSeedOnce:
    async def test_first_boot_copies_the_pool_and_flags_it(
        self, pool_and_store, test_session: AsyncSession, auto_clean_tables
    ):
        pool, store = pool_and_store

        copied = await curated.seed_once(test_session)

        assert copied is not None
        assert sorted(copied) == ["bob.png", "kimi.png"]
        assert {p.name for p in store.iterdir()} == {"bob.png", "kimi.png"}
        flag = await test_session.get(SystemFlag, curated.CURATED_IMAGES_SEEDED_FLAG)
        assert flag is not None and flag.value == "2"

    async def test_second_boot_does_nothing(
        self, pool_and_store, test_session: AsyncSession, auto_clean_tables
    ):
        pool, store = pool_and_store
        await curated.seed_once(test_session)
        # the user deletes one on purpose — deletion is allowed
        (store / "kimi.png").unlink()

        assert await curated.seed_once(test_session) is None

        # and it STAYS deleted: an additive copy per boot would resurrect it
        assert not (store / "kimi.png").exists()

    async def test_flag_present_but_store_empty_writes_nothing(
        self, pool_and_store, test_session: AsyncSession, auto_clean_tables
    ):
        """The flag is the record, not the store — the restore press is the recovery path."""
        pool, store = pool_and_store
        test_session.add(SystemFlag(key=curated.CURATED_IMAGES_SEEDED_FLAG, value="15"))
        await test_session.commit()

        assert await curated.seed_once(test_session) is None
        assert list(store.iterdir()) == []

    async def test_absent_pool_does_not_set_the_flag(
        self, tmp_path, test_session: AsyncSession, auto_clean_tables, monkeypatch
    ):
        """An install that gains the assets later can still seed — no flag over a no-op."""
        monkeypatch.setattr(curated, "curated_images_dir", lambda: tmp_path / "nope")
        monkeypatch.setattr(curated, "profile_images_dir", lambda: tmp_path / "store")

        assert await curated.seed_once(test_session) is None
        assert await test_session.get(SystemFlag, curated.CURATED_IMAGES_SEEDED_FLAG) is None
