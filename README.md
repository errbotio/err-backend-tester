err-backend-tester
==================

*This is a plugin for [errbot](https://errbot.io/)
to test whether a backend behaves consistently.*

It tests a series of basic contracts on identifiers (persons, rooms, room occupants,
`build_identifier`, `query_room`, and pickling in plugin storage) and reports any
failures as diagnostics.


Installation
------------

### Using Errbot's `!repos install`

Execute `!repos install errbotio/err-backend-tester`.

### Using `pip` (entry point package)

```bash
pip install git+https://github.com/errbotio/err-backend-tester.git
```

Errbot will automatically discover the plugin via the `errbot.plugins` entry point.


Usage
-----

Execute `!help BackendTester` to get an overview of available commands.

### Examples

Send `!private` in a direct message to the bot, and `!public` in a chatroom:

```text
!private
!public
```

The bot will run the identifier checks and respond with any `FAILED ...` diagnostics (catching
exceptions from `build_identifier()`, `query_room()`, equality comparisons, and storage pickling
so all checks run to completion), followed by `End of test`. A compliant backend outputs only
`End of test`.

### Checks Performed

- **`!private`** (direct message):
  - `mess.frm` and `mess.to` are `Person` instances, and `mess.to == bot_identifier`.
  - `build_identifier(str(id)) == id` for both `mess.to` and `mess.frm`.
  - Storing and reloading `mess.frm` and `mess.to` in Errbot plugin storage preserves equality.
- **`!public`** (chatroom / MUC):
  - `mess.frm` is a `Person` and `RoomOccupant`, `mess.frm.room` is a `Room`, and `mess.to` is a `Room`.
  - `query_room(str(mess.to)) == mess.to`.
  - `build_identifier(str(mess.to))` returns a `Room` equal to `mess.to`, and `build_identifier(str(mess.frm)) == mess.frm`.
  - Storing and reloading `mess.frm` and `mess.to` in Errbot plugin storage preserves equality.


Testing & Development
---------------------

Requires Python 3.12 or newer.

1. Create a virtual environment and install the plugin with development dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install ".[dev]"
   ```

2. Run the test suite:

   ```bash
   pytest -v
   ```

3. Run linting, import sorting, and formatting checks (or install the git pre-commit hook):

   ```bash
   ruff check .
   ruff format --check .
   ```

   To run checks automatically before every commit:

   ```bash
   pre-commit install
   pre-commit run --all-files
   ```
