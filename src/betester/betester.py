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

    @botcmd
    def private(self, mess: Message, args: str) -> Iterator[str]:
        """Send this command from a private channel."""
        if not isinstance(mess.frm, Person):
            yield "FAILED mess.frm is not a Person"

        if not isinstance(mess.to, Person):
            yield "FAILED mess.to is not a Person"

        if mess.to != self.bot_identifier:
            yield "FAILED mess.to should implement equal correctly and resolve to the bot"

        if mess.to != self.build_identifier(str(mess.to)):
            yield "FAILED self.build_identifier(str(mess.to)) should be mess.to"

        if mess.frm != self.build_identifier(str(mess.frm)):
            yield "FAILED self.build_identifier(str(mess.frm)) should be mess.frm"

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

        if mess.to != self.query_room(str(mess.to)):
            yield "FAILED self.query_room(str(mess.to)) should be mess.to"

        built_to = self.build_identifier(str(mess.to))
        if mess.to != built_to:
            yield "FAILED self.build_identifier(str(mess.to)) should be mess.to"

        if not isinstance(built_to, Room):
            yield "FAILED self.build_identifier(str(mess.to)) should be a Room"

        if mess.frm != self.build_identifier(str(mess.frm)):
            yield "FAILED self.build_identifier(str(mess.frm)) should be mess.frm"

        yield from self._check_pickling("mess.frm", mess.frm)
        yield from self._check_pickling("mess.to", mess.to)

        yield "End of test"
