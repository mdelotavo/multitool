multitool
=========

|PyPI| |Tests| |Downloads| |License|

Quickly prototype, distribute, and manage custom Python tools through a unified command-line interface.

Requires Python 3.10 or newer. The CLI already uses Python 3.10 features
such as slotted dataclasses. Older releases incorrectly advertised Python 3.7.

----------
Quickstart
----------

Create a local plugin with ``multitool plugins new NAME``. Choose a starting
point with ``--template``:

- ``default`` shows how to use Click options and read and write files.
- ``minimal`` gives you a single ``greet`` command to build on.
- ``api`` provides a ``fetch`` command for retrieving JSON from a URL.
- ``modern`` includes 15 offline Python examples and requires Python 3.15+ to run.

For example, start small with ``minimal``::

    multitool plugins new demo --template minimal
    multitool run demo greet Ada

Omit ``--template`` to use the default template::

    multitool plugins new test

Show the generated command help::

    multitool run test hello --help

Run the example command::

    multitool run test hello \
        "Hello, World!" \
        --count 3 \
        --format json \
        -vv \
        --enabled \
        --tag alpha \
        --tag beta

Edit the generated source code::

    vim ~/.multitool/plugins/test/plugin_*.py

-----
Usage
-----

.. code-block:: text

    Usage: multitool [OPTIONS] COMMAND [ARGS]...

      Quickly prototype, distribute, and manage custom Python tools through a
      unified command-line interface.

    Options:
      -V, --version  Show the version and exit.
      -h, --help     Show this message and exit.

    Commands:
      bootstrap  Create a standalone Python CLI project.
      plugins    Manage plugin repositories.
      run        Run installed plugin commands.

-------------------------
Create a standalone CLI
-------------------------

Use ``multitool bootstrap NAME [DIRECTORY]`` to create a Python 3.10+ project
in a new directory named ``NAME``. Use a package name such as ``my_tool``.
The default project includes greeting commands, REST examples and helpers
for requests, files and console output::

    multitool bootstrap my_tool
    cd my_tool
    python -m pip install -e .
    python -m my_tool hello
    python -m unittest discover -s tests -v

The default and ``api`` templates include offline tests in ``tests/test_cli.py``.
The default shows how to test a greeting, a missing argument and a mocked
API call. The API template includes the mocked request test.

Repeat ``--subcommand`` (or ``-c``) to add stubs alongside the examples.
Use lowercase letters, digits and hyphens, starting with a letter.
Use ``--minimal`` (or ``--template minimal``) for a Click-only project without
examples or tests. It creates a ``run`` stub if no commands are specified.
Edit ``NAME/submodule/commands.py`` to implement the stubs::

    multitool bootstrap release_tool --subcommand build --subcommand publish
    multitool bootstrap deploy_tool --minimal -c plan -c dry-run
    multitool bootstrap lookup projects --template api

Preview the project with ``--dry-run``. It lists paths relative to the new
project directory without creating files or directories. Remove that flag
to write the project::

    multitool bootstrap deploy_tool --minimal --split-commands -c plan -c apply --dry-run
    multitool bootstrap deploy_tool --minimal --split-commands -c plan -c apply
    cd deploy_tool
    python -m pip install -e .
    python -m deploy_tool plan --help

With ``--split-commands``, each command gets a module, including any built-in
examples. Edit ``deploy_tool/submodule/cmd_plan.py`` and
``deploy_tool/submodule/cmd_apply.py`` in this project. Register new modules
in ``deploy_tool/submodule/commands.py`` using ``cli.add_command(...)``.

Every template includes a ``.gitignore`` for virtual environments, Python
caches, build output, test artifacts and ``.env``.

----------------
Managing plugins
----------------

Plugins are distributed as Git repositories containing Click commands.

The ``plugins`` command manages plugin repositories, while installed plugin
commands are available under ``multitool run``.

Git is required to install or update plugins. If Git is unavailable, the
``plugins`` command cannot install repositories, although plugins can still be
installed manually by copying them into::

    ~/.multitool/plugins/PLUGIN_NAME/

^^^^^^^^^^^^^^^^
Creating plugins
^^^^^^^^^^^^^^^^

Create a new plugin scaffold with::

    multitool plugins new PLUGIN_NAME

The default example demonstrates Click options and file handling.
For a smaller command or a JSON API client, choose a template::

    multitool plugins new welcome --template minimal
    multitool run welcome greet Ada
    multitool plugins new lookup --template api
    multitool run lookup fetch https://api.github.com/repos/python/cpython

The ``modern`` template is a hands-on tour of Python 3.6 through 3.15.
It requires Python 3.15 or newer to run. All examples work offline::

    multitool plugins new settings --template modern
    multitool run settings --help
    multitool run settings progress 3 4
    multitool run settings summary "api:ok web:ok api:error"
    multitool run settings logs --debug svc-api.log:error api:error web:ok
    multitool run settings local-time UTC
    multitool run settings deltas a,b,c 4,7,6
    multitool run settings route 503
    multitool run settings validate '{}' '[]'
    multitool run settings snapshot hello
    multitool run settings defaults --timeout 10
    multitool run settings config 'environment = "staging"'
    multitool run settings batch a b c
    multitool run settings override production
    multitool run settings html "Tom & Ana"
    multitool run settings labels red,blue blue,green
    multitool run settings lookup '{"enabled":false}' enabled

Open the generated ``README.md`` for a guide to each feature and the
corresponding Python release notes. The generated module includes reusable
functions and classes for parsing settings, batching items and escaping HTML.

You can generate the plugin on older supported versions. The default,
minimal and API templates still run on Python 3.10 and newer.

Each plugin is created under::

    ~/.multitool/plugins/PLUGIN_NAME/

The generated structure includes::

    PLUGIN_NAME/
    ├── __init__.py
    ├── plugin_<unique-id>.py
    ├── multitool-info.json
    ├── README.md
    └── LICENSE

The generated plugin contains a Click command group named
``PLUGIN_NAME`` and an example ``hello`` command. Add additional commands
to the generated ``plugin_<unique-id>.py`` module.

Test the plugin locally with::

    multitool run PLUGIN_NAME -h

To distribute the plugin:

1. Initialize the plugin directory as a Git repository::

       cd ~/.multitool/plugins/PLUGIN_NAME
       git init

2. Commit and push it to a remote Git repository such as GitHub or GitLab.

3. Add the repository URL to the Multitool configuration::

       [sources]
       PLUGIN_NAME = https://github.com/<user>/PLUGIN_NAME.git

4. Install or update plugins::

       multitool plugins update

Alternatively, copy the plugin directory directly into another Multitool
plugins directory to use it locally.

^^^^^^^^^^^
Configuring
^^^^^^^^^^^

.. warning::

   Multitool is intended for personal use. It is recommended
   that you use only plugins that you or your team develop.

   **Only install or update plugins from sources you trust.** Multitool
   imports installed plugins at startup, so their Python code can run even
   when you only request help. That code can access files and credentials
   available to your account. Before adding a source or running
   ``multitool plugins update``, review the repository, recent changes and
   declared dependencies. Updates can install dependencies automatically.

Add a plugin repository with::

    multitool plugins add https://github.com/mdelotavo/multitool-plugins.git

By default, the repository name is used as the source key. To specify your own
key::

    multitool plugins add https://github.com/mdelotavo/multitool-plugins.git --key example

Remove a configured plugin source by key::

    multitool plugins remove multitool-plugins

Or remove it by URL::

    multitool plugins remove https://github.com/mdelotavo/multitool-plugins.git

Apply configuration changes (install new plugins and update existing plugins)
with::

    multitool plugins update

For bulk edits, you can edit the configuration file directly::

    multitool plugins configure

To automatically apply configuration changes after saving and closing the file
(install new plugins, update existing plugins, and prune removed plugins), use::

    multitool plugins configure -a

Example configuration::

    [sources]
    multitool-plugins = https://github.com/mdelotavo/multitool-plugins.git

Configured repositories are cloned into::

    ~/.multitool/plugins/

Multiple repositories may be configured as long as each source key is unique.

^^^^^^^^^^
Installing
^^^^^^^^^^

Install the example plugins::

    multitool plugins add https://github.com/mdelotavo/multitool-plugins.git

    multitool plugins update

    multitool plugins show
    multitool plugins show -n multitool-plugins
    multitool plugins show -n multitool-plugins --show-commit-only
    multitool plugins show -n multitool-plugins --show-dependencies-only

    multitool run examples -h

^^^^^^^^
Updating
^^^^^^^^

Install new plugins, update existing ones, and automatically install any Python
dependencies declared in the Requires field of the plugin's
multitool-info.json file::

    multitool plugins update

Update a specific plugin only::

    multitool plugins update -n PLUGIN_NAME

The Requires field is where a plugin declares the Python packages it
depends on. Any packages listed will be installed automatically when
multitool plugins update is run. For example::

  {
    "Homepage": "",
    "Requires": "click>=8.5.1 click-aliases>=1.0.7 click-option-group>=0.5.10 GitPython>=3.2.1",
    "Maintainer": "",
    "Description-en": ""
  }

If one or more dependencies could not be installed automatically, multitool
will report the failures and display the appropriate pip command to install
the remaining packages manually. For example::

    Updating plugins
    ----------------
    Updating multitool-plugins... Done
    Updating test... Skipped Git pull (not a Git repository)

    Checking Python package dependencies
    ------------------------------------
    Checked GitPython (GitPython>=3.2.1)... 3.2.1 installed
    Installing asdfasdfasdf... Failed
    Checked click-aliases (click-aliases>=1.0.7)... 1.0.7 installed
    Checked click-option-group (click-option-group>=0.5.10)... 0.5.10 installed
    Checked click (click>=8.5.1)... 8.5.1 installed
    Installing qwerqwerqwer>=8.1.3... Failed
    Checked tabulate (tabulate)... 0.9.0 installed

    The following dependencies could not be installed automatically:
      asdfasdfasdf
      qwerqwerqwer>=8.1.3

    Try installing them manually:
      /usr/bin/python3 -m pip install asdfasdfasdf qwerqwerqwer>=8.1.3

You can also display a plugin's declared dependencies at any time::

    multitool plugins show --name PLUGIN_NAME --show-dependencies-only

^^^^^^^^^^^^^^^^^^^
Deleting one plugin
^^^^^^^^^^^^^^^^^^^

Delete a locally created or copied plugin by its directory name::

    multitool plugins delete demo

For a configured plugin, use its source key::

    multitool plugins delete multitool-plugins

Or use its URL::

    multitool plugins delete https://github.com/mdelotavo/multitool-plugins.git

Review the prompt before confirming. This permanently deletes the entire
selected directory, including local edits and any other commands it contains.
It also removes the matching source so updates will not reinstall it.
Other directories are left alone. Use ``--yes`` to skip confirmation.

^^^^^^^
Pruning
^^^^^^^

To keep the files and remove only the source, use::

    multitool plugins remove multitool-plugins

To delete **all** unconfigured Git plugin repositories, run::

    multitool plugins prune

Review the listed directories before confirming. Pruning permanently deletes
all their files, including uncommitted changes. Press Enter to cancel.
Local plugins without Git metadata are skipped.

To skip confirmation in a script, run::

    multitool plugins prune --yes

``multitool plugins configure -a`` also prompts before pruning. Add ``--yes``
to skip that prompt. Cancelling pruning leaves edits and newly installed
repositories in place.

^^^^^^^
Showing
^^^^^^^

Show configured repositories::

    multitool plugins show

Or inspect a specific repository::

    multitool plugins show -n PLUGIN_NAME --show-commit-only
    multitool plugins show -n PLUGIN_NAME --show-dependencies-only

---------------
Troubleshooting
---------------

If a plugin fails to install or load, check the log file::

    ~/.multitool/multitool.log

It contains installation, dependency, and Git-related errors.


----------------------------
Troubleshooting API requests
----------------------------

Check the command's ``--help`` for verbosity support. For example::

    multitool plugins show -v

On commands using multitool's shared verbose option, ``-v`` enables tracing
for Python HTTP clients that use ``http.client``. For an API error, check the
request path, response status and headers. A command that makes no HTTP
requests may print nothing extra. Redact tokens, cookies and request bodies
before sharing output.

``-vv`` sets level 2. The HTTP trace is the same at both levels. Only
commands that explicitly emit level 2 messages show more detail. The built-in
commands currently have no such messages. Plugins can define their own
flags. The default ``hello`` example simply includes the count in its result.

.. |PyPI| image:: https://img.shields.io/pypi/v/multitool
   :target: https://pypi.org/project/multitool/

.. |Tests| image:: https://github.com/mdelotavo/multitool/actions/workflows/tests.yml/badge.svg
   :target: https://github.com/mdelotavo/multitool/actions/workflows/tests.yml

.. |Downloads| image:: https://pepy.tech/badge/multitool
   :target: https://pepy.tech/project/multitool

.. |License| image:: https://img.shields.io/pypi/l/multitool
   :target: https://opensource.org/licenses/MIT

.. _`click`: https://click.palletsprojects.com/
.. _`multitool-plugins`: https://github.com/mdelotavo/multitool-plugins
.. _`public plugins repository`: https://github.com/mdelotavo/multitool-plugins

-------------
Running tests
-------------

PyPI installs allow newer compatible dependencies. CI tests Python 3.10
through 3.15 with both the pinned development versions and the latest
compatible versions. To test the pinned versions in a virtual environment,
run these commands from the repository root::

    python -m pip install -r requirements.txt
    python -m pytest

For a coverage report, run ``bash tools/runtests.sh``.
