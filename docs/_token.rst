The following configuration keys are supported by every plugin that
uses an authentication token (via ``get_token``). See the
:func:`did.base.get_token` documentation for the exact semantics.

token
    Token string directly included in the config. Has the highest
    priority, overriding ``token_file`` and ``token_command``.

token_file
    Path to the file where the token is stored. Has a higher priority
    over ``token_command``.

token_command
    Shell-style command line whose stdout is used as the token, e.g.
    ``bw get password did`` or ``op read op://Personal/did/token``.
    The command is parsed with ``shlex`` and executed directly,
    without a shell. It inherits the environment of ``did``, so
    variables such as ``BW_SESSION`` are visible to it, but there is
    no shell expansion: pipes, redirects, ``$VAR`` substitution and
    globs are not interpreted. Wrap the command in ``sh -c '...'``
    if you need any of those. The result is cached for the lifetime
    of the ``did`` process; failures are not cached, so transient
    errors can be retried.
