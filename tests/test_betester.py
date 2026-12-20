import importlib.metadata
import pickle
from pathlib import Path
from unittest.mock import patch

from errbot.backends.base import Message, Person, Room, RoomOccupant
from errbot.utils import entry_point_plugins, find_roots

pytest_plugins = ["errbot.backends.test"]


class PicklingStorage:
    """In-memory storage that round-trips values through pickle, like ShelfStorage."""

    def __init__(self):
        self._data: dict[str, bytes] = {}

    def get(self, key: str):
        return pickle.loads(self._data[key])

    def set(self, key: str, value) -> None:
        self._data[key] = pickle.dumps(value)


class FakeRoom(Room):
    def __init__(self, name: str):
        self._name = name

    def __str__(self) -> str:
        return self._name

    def __eq__(self, other: object) -> bool:
        return isinstance(other, FakeRoom) and self._name == other._name


class FakePerson(Person):
    def __init__(self, name: str):
        self._name = name

    @property
    def person(self) -> str:
        return self._name

    @property
    def client(self) -> str | None:
        return None

    @property
    def nick(self) -> str:
        return self._name

    @property
    def fullname(self) -> str:
        return self._name

    aclattr = person

    def __str__(self) -> str:
        return self._name

    def __eq__(self, other: object) -> bool:
        return isinstance(other, FakePerson) and self._name == other._name


class FakeOccupant(FakePerson, RoomOccupant):
    def __init__(self, name: str, room: object):
        super().__init__(name)
        self._room = room

    @property
    def room(self):
        return self._room

    def __str__(self) -> str:
        return f"{self._name}@{self._room}"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, FakeOccupant) and self._name == other._name and self._room == other._room


class BadPicklePerson(FakePerson):
    def __getstate__(self) -> dict[str, str]:
        return {"_name": f"{self._name}-corrupted"}


class UnpicklablePerson(FakePerson):
    def __reduce__(self):
        raise TypeError("cannot pickle identifier")


class TestPackaging:
    def test_entry_point_registered(self):
        eps = importlib.metadata.entry_points(group="errbot.plugins")
        names = [ep.name for ep in eps]
        assert "betester" in names

        ep = next(ep for ep in eps if ep.name == "betester")
        plugin_cls = ep.load()
        assert plugin_cls.__name__ == "BackendTester"

    def test_entry_point_discovers_plug_file(self):
        paths = entry_point_plugins("errbot.plugins")
        plug_files = [Path(p) / "betester.plug" for p in paths if (Path(p) / "betester.plug").exists()]
        assert plug_files, "Expected betester.plug to be discoverable via errbot.plugins entry point"

    def test_repo_root_discovers_plug_file(self):
        repo_root = Path(__file__).resolve().parent.parent
        roots = find_roots(str(repo_root))
        expected = str(repo_root / "src" / "betester")
        assert expected in roots


class TestBackendTesterCommands:
    def _plugin(self, testbot):
        return testbot.bot.plugin_manager.plugins["BackendTester"]

    def test_plugin_loads_and_shows_in_status_and_help(self, testbot):
        testbot.push_message("!status plugins")
        assert "BackendTester" in testbot.pop_message()

        testbot.push_message("!help BackendTester")
        help_text = testbot.pop_message()
        assert "private" in help_text
        assert "public" in help_text

    def test_private_passes_on_testbot(self, testbot):
        testbot.push_message("!private")
        response = testbot.pop_message()
        assert response == "End of test"

    def test_private_reports_non_person_and_bot_mismatch(self, testbot):
        plugin = self._plugin(testbot)
        room = FakeRoom("#general")
        mess = Message(body="!private", frm=room, to=room)

        with patch.object(plugin, "build_identifier", side_effect=lambda s: FakePerson(f"other:{s}")):
            results = list(plugin.private(mess, ""))

        assert "FAILED mess.frm is not a Person" in results
        assert "FAILED mess.to is not a Person" in results
        assert "FAILED mess.to should implement equal correctly and resolve to the bot" in results
        assert "FAILED self.build_identifier(str(mess.to)) should be mess.to" in results
        assert "FAILED self.build_identifier(str(mess.frm)) should be mess.frm" in results
        assert results[-1] == "End of test"

    def test_private_reports_pickle_mismatch_and_exception(self, testbot):
        plugin = self._plugin(testbot)
        bad_frm = BadPicklePerson("alice")
        unpicklable_to = UnpicklablePerson("bot")
        mess = Message(body="!private", frm=bad_frm, to=unpicklable_to)

        with (
            patch.object(plugin, "_store", PicklingStorage()),
            patch.object(plugin._bot, "bot_identifier", unpicklable_to),
            patch.object(
                plugin,
                "build_identifier",
                side_effect=lambda s: bad_frm if s == "alice" else unpicklable_to,
            ),
        ):
            results = list(plugin.private(mess, ""))

        assert "FAILED mess.frm is different from its pickled version" in results
        assert any(r.startswith("FAILED storing mess.to resulted in an exception") for r in results)
        assert results[-1] == "End of test"

    def test_private_reports_frm_pickle_exception_and_to_pickle_mismatch(self, testbot):
        plugin = self._plugin(testbot)
        unpicklable_frm = UnpicklablePerson("alice")
        bad_to = BadPicklePerson("bot")
        mess = Message(body="!private", frm=unpicklable_frm, to=bad_to)

        with (
            patch.object(plugin, "_store", PicklingStorage()),
            patch.object(plugin._bot, "bot_identifier", bad_to),
            patch.object(
                plugin,
                "build_identifier",
                side_effect=lambda s: unpicklable_frm if s == "alice" else bad_to,
            ),
        ):
            results = list(plugin.private(mess, ""))

        assert any(r.startswith("FAILED storing mess.frm resulted in an exception") for r in results)
        assert "FAILED mess.to is different from its pickled version" in results
        assert results[-1] == "End of test"

    def test_public_passes_with_compliant_identifiers(self, testbot):
        plugin = self._plugin(testbot)
        room = FakeRoom("#general")
        occupant = FakeOccupant("alice", room)
        mess = Message(body="!public", frm=occupant, to=room)

        def fake_build_identifier(text: str):
            if text == str(room):
                return FakeRoom(text)
            if text == str(occupant):
                return FakeOccupant("alice", FakeRoom("#general"))
            return FakePerson(text)

        with (
            patch.object(plugin, "_store", PicklingStorage()),
            patch.object(plugin, "query_room", side_effect=lambda name: FakeRoom(name)),
            patch.object(plugin, "build_identifier", side_effect=fake_build_identifier),
        ):
            results = list(plugin.public(mess, ""))

        assert results == ["End of test"]

    def test_public_in_private_chat_reports_failures_without_crashing(self, testbot):
        testbot.push_message("!public")
        messages = []
        while True:
            msg = testbot.pop_message()
            messages.append(msg)
            if msg == "End of test":
                break

        assert "FAILED mess.frm is not a RoomOccupant" in messages
        assert "FAILED mess.frm.room is not a Room" in messages
        assert "FAILED mess.to is not a Room" in messages
        assert "FAILED self.query_room(str(mess.to)) should be mess.to" in messages
        assert "FAILED self.build_identifier(str(mess.to)) should be a Room" in messages
        assert messages[-1] == "End of test"

    def test_public_reports_all_identifier_and_pickle_failures(self, testbot):
        plugin = self._plugin(testbot)
        bad_occupant = FakeOccupant("alice", room="not-a-room")
        bad_to = BadPicklePerson("not-a-room")
        mess = Message(body="!public", frm=bad_occupant, to=bad_to)

        with (
            patch.object(plugin, "_store", PicklingStorage()),
            patch.object(plugin, "query_room", return_value=FakeRoom("#other")),
            patch.object(plugin, "build_identifier", return_value=FakePerson("mismatch")),
        ):
            results = list(plugin.public(mess, ""))

        assert "FAILED mess.frm.room is not a Room" in results
        assert "FAILED mess.to is not a Room" in results
        assert "FAILED self.query_room(str(mess.to)) should be mess.to" in results
        assert "FAILED self.build_identifier(str(mess.to)) should be mess.to" in results
        assert "FAILED self.build_identifier(str(mess.to)) should be a Room" in results
        assert "FAILED self.build_identifier(str(mess.frm)) should be mess.frm" in results
        assert "FAILED mess.to is different from its pickled version" in results
        assert results[-1] == "End of test"

    def test_public_reports_non_person_frm(self, testbot):
        plugin = self._plugin(testbot)
        room = FakeRoom("#general")
        mess = Message(body="!public", frm=room, to=room)

        with (
            patch.object(plugin, "query_room", return_value=room),
            patch.object(plugin, "build_identifier", return_value=room),
        ):
            results = list(plugin.public(mess, ""))

        assert "FAILED mess.frm is not a Person" in results
        assert "FAILED mess.frm is not a RoomOccupant" in results
        assert "FAILED mess.frm.room is not a Room" in results
        assert results[-1] == "End of test"

    def test_private_reports_build_identifier_exception_and_continues(self, testbot):
        plugin = self._plugin(testbot)
        frm = FakePerson("alice")
        to = FakePerson("bot")
        mess = Message(body="!private", frm=frm, to=to)

        with (
            patch.object(plugin._bot, "bot_identifier", to),
            patch.object(plugin, "build_identifier", side_effect=ValueError("invalid identifier")),
        ):
            results = list(plugin.private(mess, ""))

        assert any(r.startswith("FAILED self.build_identifier(str(mess.to)) resulted in an exception") for r in results)
        assert any(
            r.startswith("FAILED self.build_identifier(str(mess.frm)) resulted in an exception") for r in results
        )
        assert results[-1] == "End of test"

    def test_public_reports_query_room_and_eq_exceptions_and_continues(self, testbot):
        plugin = self._plugin(testbot)

        class BrokenEqRoom(FakeRoom):
            def __eq__(self, other: object) -> bool:
                if not isinstance(other, BrokenEqRoom):
                    raise AttributeError("other has no _name")
                return super().__eq__(other)

        room = BrokenEqRoom("#general")
        occupant = FakeOccupant("alice", room)
        mess = Message(body="!public", frm=occupant, to=room)

        with (
            patch.object(plugin, "query_room", side_effect=RuntimeError("room lookup failed")),
            patch.object(plugin, "build_identifier", return_value=FakePerson("alice")),
        ):
            results = list(plugin.public(mess, ""))

        assert any(r.startswith("FAILED self.query_room(str(mess.to)) resulted in an exception") for r in results)
        assert any(
            r.startswith("FAILED comparing mess.to with self.build_identifier(str(mess.to)) resulted in an exception")
            for r in results
        )
        assert "FAILED self.build_identifier(str(mess.to)) should be mess.to" in results
        assert "FAILED self.build_identifier(str(mess.to)) should be a Room" in results
        assert "FAILED self.build_identifier(str(mess.frm)) should be mess.frm" in results
        assert results[-1] == "End of test"
