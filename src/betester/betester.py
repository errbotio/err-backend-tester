from collections.abc import Iterator
from typing import Any

from errbot import BotPlugin, botcmd
from errbot.backends.base import Message, Person, Room, RoomOccupant


class BackendTester(BotPlugin):
    """Commands to test an Errbot backend."""

    def _check_pickling(self, key: str, identifier: Any) -> Iterator[str]:
        """Verify that an identifier survives being stored and retrieved from plugin storage."""
        try:
            self[key] = identifier
            if identifier != self[key]:
                yield f"FAILED {key} is different from its pickled version"
        except Exception as exc:
            yield f"FAILED storing {key} resulted in an exception {exc}"

    def _check_build_identifier(self, label: str, identifier: Any, expect_room: bool = False) -> Iterator[str]:
        """Verify that build_identifier(str(identifier)) succeeds and equals identifier."""
        try:
            built = self.build_identifier(str(identifier))
        except Exception as exc:
            yield f"FAILED self.build_identifier(str({label})) resulted in an exception {exc}"
            return

        try:
            equal = identifier == built
        except Exception as exc:
            yield f"FAILED comparing {label} with self.build_identifier(str({label})) resulted in an exception {exc}"
            equal = False

        if not equal:
            yield f"FAILED self.build_identifier(str({label})) should be {label}"

        if expect_room and not isinstance(built, Room):
            yield f"FAILED self.build_identifier(str({label})) should be a Room"

    def _check_query_room(self, label: str, identifier: Any) -> Iterator[str]:
        """Verify that query_room(str(identifier)) succeeds and equals identifier."""
        try:
            room = self.query_room(str(identifier))
        except Exception as exc:
            yield f"FAILED self.query_room(str({label})) resulted in an exception {exc}"
            return

        try:
            equal = identifier == room
        except Exception as exc:
            yield f"FAILED comparing {label} with self.query_room(str({label})) resulted in an exception {exc}"
            equal = False

        if not equal:
            yield f"FAILED self.query_room(str({label})) should be {label}"

    @botcmd
    def private(self, mess: Message, args: str) -> Iterator[str]:
        """Send this command from a private channel."""
        if not isinstance(mess.frm, Person):
            yield "FAILED mess.frm is not a Person"

        if not isinstance(mess.to, Person):
            yield "FAILED mess.to is not a Person"

        try:
            is_bot = mess.to == self.bot_identifier
        except Exception as exc:
            yield f"FAILED comparing mess.to with self.bot_identifier resulted in an exception {exc}"
            is_bot = False

        if not is_bot:
            yield "FAILED mess.to should implement equal correctly and resolve to the bot"

        yield from self._check_build_identifier("mess.to", mess.to)
        yield from self._check_build_identifier("mess.frm", mess.frm)

        yield from self._check_pickling("mess.frm", mess.frm)
        yield from self._check_pickling("mess.to", mess.to)

        yield "End of test"

    @botcmd
    def public(self, mess: Message, args: str) -> Iterator[str]:
        """Send this command from a public channel."""
        if not isinstance(mess.frm, Person):
            yield "FAILED mess.frm is not a Person"

        if not isinstance(mess.frm, RoomOccupant):
            yield "FAILED mess.frm is not a RoomOccupant"

        if not isinstance(getattr(mess.frm, "room", None), Room):
            yield "FAILED mess.frm.room is not a Room"

        if not isinstance(mess.to, Room):
            yield "FAILED mess.to is not a Room"

        yield from self._check_query_room("mess.to", mess.to)
        yield from self._check_build_identifier("mess.to", mess.to, expect_room=True)
        yield from self._check_build_identifier("mess.frm", mess.frm)

        yield from self._check_pickling("mess.frm", mess.frm)
        yield from self._check_pickling("mess.to", mess.to)

        yield "End of test"
