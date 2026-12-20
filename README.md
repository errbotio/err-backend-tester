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

The bot will run the identifier checks and respond with any failure diagnostics, followed by `End of test`.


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
